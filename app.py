import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import io

# --- App Title and Description ---
st.set_page_config(page_title="Inventory Pivot Table Generator", layout="wide")
st.title("📦 Inventory Pivot Table Generator")
st.write("Upload your inventory report to filter SKUs and generate a formatted pivot table.")

# --- 1. File Uploader ---
uploaded_file = st.file_uploader("Upload your CSV file", type=["csv"])

if uploaded_file is not None:
    # Load the uploaded dataset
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
    col1.metric("Original Row Count", len(df))
    
    filtered_df = df[~df['SKU ID'].isin(skus_to_remove)]
    
    col2.metric("New Row Count", len(filtered_df))
    col3.metric("Rows Removed", len(df) - len(filtered_df))

    # --- 3. Pivot Table Generation ---
    cols_to_sum = [
        'unstacked_qoh', 
        'Return QOH', 
        'Miscellaneous QOH', 
        'Secondary QOH', 
        'Primary QOH'
    ]

    # Create the pivot table
    pivot_df = pd.pivot_table(
        filtered_df, 
        index='fc', 
        values=cols_to_sum, 
        aggfunc='sum',
        margins=True, 
        margins_name='Grand Total'
    )

    # Reorder columns and reset index
    pivot_df = pivot_df[cols_to_sum].reset_index()
    
    # Rename columns
    pivot_df = pivot_df.rename(columns={
        'fc': 'Store name',
        'unstacked_qoh': 'Sum of unstacked_qoh',
        'Return QOH': 'Sum of Return QOH',
        'Miscellaneous QOH': 'Sum of Miscellaneous QOH',
        'Secondary QOH': 'Sum of Secondary QOH',
        'Primary QOH': 'Sum of Primary QOH'
    })

    # Display the pivot table in the app
    st.subheader("Generated Pivot Table")
    st.dataframe(pivot_df, use_container_width=True)

    # --- 4. Generate Image for Download ---
    # Create the plot using matplotlib
    fig, ax = plt.subplots(figsize=(12, 3)) 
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

    # Style header row
    for (row, col), cell in table.get_celld().items():
        if row == 0:
            cell.set_text_props(weight='bold')
            cell.set_facecolor('#d3d3d3')

    # Save image to an in-memory buffer (so we don't have to save it to the hard drive)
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
            file_name="exact_store_pivot_table.csv",
            mime="text/csv"
        )
        
    with col_dl3:
        st.download_button(
            label="Download Table as Image (PNG)",
            data=img_buffer,
            file_name="store_pivot_table_image.png",
            mime="image/png"
        )