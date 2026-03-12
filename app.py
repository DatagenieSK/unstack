import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import io

# --- App Title and Description ---
st.set_page_config(page_title="Inventory Pivot Table Generator", layout="wide")
st.title("📦 Inventory Pivot Table Generator")
st.write("Upload your inventory report (.csv or .csv.gz) to filter SKUs and generate a sorted pivot table.")

# --- 1. File Uploader (Now accepts .gz files) ---
uploaded_file = st.file_uploader("Upload your CSV or GZ file", type=["csv", "gz"])

if uploaded_file is not None:
    # --- Read the File (Auto-detects gzip) ---
    if uploaded_file.name.endswith('.gz'):
        df = pd.read_csv(uploaded_file, compression='gzip')
    else:
        df = pd.read_csv(uploaded_file)
    
    # List of SKU IDs to remove
    skus_to_remove = [
        40325691, 40325692, 40325693, 40326926, 40326927, 40326928, 
        40326929, 40326930, 40326931, 40326932, 40326933, 40326934, 
        40326935, 40326936, 40326937, 40326944, 40326945, 40326946, 
        40326947, 40326948, 40326949, 40347241, 40361027, 40361028, 
        40361029, 40361030, 40361031, 40361032
    ]

    # --- 2. Data Filtering ---
    st.subheader("Data Processing Summary")
    col1, col2, col3 = st.columns(3)
    
    filtered_df = df[~df['SKU ID'].isin(skus_to_remove)]
    
    col1.metric("Original Row Count", len(df))
    col2.metric("New Row Count", len(filtered_df))
    col3.metric("Rows Removed", len(df) - len(filtered_df))

    # --- Quick Diagnostic: Show Stores Found ---
    unique_stores = filtered_df['fc'].nunique()
    st.info(f"✅ Successfully found {unique_stores} unique stores in this file.")

    # --- 3. Pivot Table Generation & Sorting ---
    cols_to_sum = [
        'unstacked_qoh', 
        'Return QOH', 
        'Miscellaneous QOH', 
        'Secondary QOH', 
        'Primary QOH'
    ]

    # Create the base pivot table
    pivot_df = pd.pivot_table(
        filtered_df, 
        index='fc', 
        values=cols_to_sum, 
        aggfunc='sum',
        margins=True, 
        margins_name='Grand Total'
    )

    # Reorder columns to your requested sequence
    pivot_df = pivot_df[cols_to_sum]

    # --- SORTING LOGIC (Largest to Smallest Unstacked QOH) ---
    main_rows = pivot_df.iloc[:-1].copy() # Everything except Grand Total
    grand_total_row = pivot_df.iloc[-1:].copy() # Only the Grand Total row

    # Sort the stores
    main_rows = main_rows.sort_values(by='unstacked_qoh', ascending=False)

    # Put them back together with Grand Total at the bottom
    pivot_df = pd.concat([main_rows, grand_total_row])

    # Reset index and rename columns for the final display
    pivot_df = pivot_df.reset_index()
    pivot_df = pivot_df.rename(columns={
        'fc': 'Store name',
        'unstacked_qoh': 'Sum of unstacked_qoh',
        'Return QOH': 'Sum of Return QOH',
        'Miscellaneous QOH': 'Sum of Miscellaneous QOH',
        'Secondary QOH': 'Sum of Secondary QOH',
        'Primary QOH': 'Sum of Primary QOH'
    })

    # Display the pivot table in the app
    st.subheader("Generated Pivot Table (Sorted by Unstacked QOH)")
    st.dataframe(pivot_df, use_container_width=True)

    # --- 4. Generate Image for Download ---
    # We increased the height dynamically based on the number of stores so they all fit!
    fig_height = max(4, len(pivot_df) * 0.4) 
    fig, ax = plt.subplots(figsize=(12, fig_height)) 
    ax.axis('tight')
    ax.axis('off')

    table = ax.table(
        cellText=pivot_df.values,
        colLabels=pivot_df.columns,
        cellLoc='center',
        loc='center'
    )

    table.auto_set_font_size(False)
    table.set_fontsize(10)
    table.scale(1.2, 1.8) 

    for (row, col), cell in table.get_celld().items():
        if row == 0:
            cell.set_text_props(weight='bold')
            cell.set_facecolor('#d3d3d3')
        if row == len(pivot_df):
            cell.set_text_props(weight='bold')

    img_buffer = io.BytesIO()
    plt.savefig(img_buffer, format='png', bbox_inches='tight', dpi=300)
    img_buffer.seek(0)

    # --- 5. Download Buttons ---
    st.subheader("📥 Download Outputs")
    col_dl1, col_dl2, col_dl3 = st.columns(3)
    
    with col_dl1:
        st.download_button(
            label="Download Filtered Data (CSV)",
            data=filtered_df.to_csv(index=False).encode('utf-8'),
            file_name="filtered_qoh_report.csv",
            mime="text/csv"
        )
        
    with col_dl2:
        st.download_button(
            label="Download Pivot Table (CSV)",
            data=pivot_df.to_csv(index=False).encode('utf-8'),
            file_name="sorted_store_pivot_table.csv",
            mime="text/csv"
        )
        
    with col_dl3:
        st.download_button(
            label="Download Table as Image (PNG)",
            data=img_buffer,
            file_name="sorted_store_pivot_table.png",
            mime="image/png"
        )
