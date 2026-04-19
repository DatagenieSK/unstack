import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import io

# --- App Title and Description ---
st.set_page_config(page_title="Inventory Pivot Table Generator", layout="wide")
st.title("📦 Inventory Pivot Table Generator")
st.write("Upload your inventory report to filter SKUs and generate a sorted pivot table.")

# --- 1. File Uploader ---
# Added support for Excel and compressed formats
uploaded_file = st.file_uploader(
    "Upload your file (CSV, Excel, or GZ/ZIP)", 
    type=["csv", "xlsx", "xls", "gz", "zip"]
)

if uploaded_file is not None:
    # --- Data Loading Logic ---
    try:
        file_name = uploaded_file.name.lower()
        
        if file_name.endswith(('.xlsx', '.xls')):
            # Requires 'openpyxl' installed in your environment for .xlsx
            df = pd.read_excel(uploaded_file)
        elif file_name.endswith('.gz'):
            df = pd.read_csv(uploaded_file, compression='gzip')
        elif file_name.endswith('.zip'):
            df = pd.read_csv(uploaded_file, compression='zip')
        else:
            # Default fallback for standard .csv
            df = pd.read_csv(uploaded_file)
            
    except Exception as e:
        st.error(f"Error reading the file: {e}")
        st.stop()
    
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
    
    # Check if 'SKU ID' exists before filtering to avoid KeyError
    if 'SKU ID' not in df.columns:
        st.error("The uploaded file does not contain a 'SKU ID' column.")
        st.stop()
        
    filtered_df = df[~df['SKU ID'].isin(skus_to_remove)]
    
    col1.metric("Original Row Count", len(df))
    col2.metric("New Row Count", len(filtered_df))
    col3.metric("Rows Removed", len(df) - len(filtered_df))

    # --- 3. Pivot Table Generation & Sorting ---
    cols_to_sum = [
        'unstacked_qoh', 
        'Return QOH', 
        'Miscellaneous QOH', 
        'Secondary QOH', 
        'Primary QOH'
    ]

    # Ensure all required columns exist in the dataframe
    missing_cols = [col for col in cols_to_sum + ['fc'] if col not in df.columns]
    if missing_cols:
        st.error(f"Missing required columns in the dataset: {', '.join(missing_cols)}")
        st.stop()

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

    # --- SORTING LOGIC ---
    # We separate the Grand Total row so it doesn't get moved to the top during sorting
    main_rows = pivot_df.iloc[:-1].copy() # Everything except Grand Total
    grand_total_row = pivot_df.iloc[-1:].copy() # Only the Grand Total row

    # Sort the stores from Largest to Smallest based on unstacked_qoh
    main_rows = main_rows.sort_values(by='unstacked_qoh', ascending=False)

    # Put them back together with Grand Total at the bottom
    pivot_df = pd.concat([main_rows, grand_total_row])
    # ---------------------------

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
    fig, ax = plt.subplots(figsize=(12, 4)) 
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
        # Highlight the Grand Total row at the bottom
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