# Here
import pandas as pd
import pandas as pd
from openpyxl import load_workbook
import xlwings as xw


def write_dataframe_to_excel(template_path, output_path, data_dict):
    """
    Writes multiple DataFrames to specific sheets in an Excel workbook.

    Parameters:
    - template_path (str): Path to the template Excel file.
    - output_path (str): Path where the output Excel file will be saved.
    - data_dict (dict): A dictionary where keys are sheet names and values are DataFrames.
    """
    # Load the workbook once
    workbook = load_workbook(template_path)

    # Loop through the dictionary and write each DataFrame to its corresponding sheet
    for sheet_name, df in data_dict.items():
        worksheet = workbook[sheet_name]  # Select the sheet
        for row_idx, row in enumerate(
            df.values, start=2
        ):  # Adjust the row index if needed
            for col_idx, value in enumerate(row, start=1):
                worksheet.cell(row=row_idx, column=col_idx, value=value)
        print(f"Data written to sheet '{sheet_name}'.")

    # Save the updated workbook after all data is written
    workbook.save(output_path)
    workbook.close()
    print(f"Workbook saved to {output_path}.")


def write_dataframe_to_excel_with_slicers(
    template_path, output_path, data_dict
):
    """
    Writes multiple DataFrames to specific sheets in an Excel workbook, preserving slicers and other Excel features.

    Parameters:
    - template_path (str): Path to the template Excel file.
    - output_path (str): Path where the output Excel file will be saved.
    - data_dict (dict): A dictionary where keys are sheet names and values are DataFrames.
    """
    # Open the workbook
    app = xw.App(visible=False)  # Start Excel in the background
    workbook = app.books.open(template_path)

    # Loop through the dictionary and write each DataFrame to its corresponding sheet
    available_sheets = [
        sheet.name for sheet in workbook.sheets
    ]  # For debugging
    print(
        "Available sheets:", available_sheets
    )  # For debugging
    for sheet_name, df in data_dict.items():
        try:
            sheet = workbook.sheets[sheet_name]
            # Clear the existing data from the sheet (optional)
            sheet.range("A2").expand().clear_contents()
            # Write the DataFrame to the sheet
            sheet.range("A2").value = df.values
        except Exception as e:
            print(f"Error writing to sheet '{sheet_name}': {e}")

    # Save the workbook to the output path
    workbook.save(output_path)
    workbook.close()
    app.quit()
    print(f"Workbook saved to {output_path} with slicers preserved.")
