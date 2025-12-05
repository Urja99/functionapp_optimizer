import pandas as pd
from codes_idn.constants import (
    sheet_names,
    material_group,
    demand_drop_pct,
    price_ladder,
)

def load_static_data(
    data_path: str, min_max_data: str, coeff_data: str
) -> [pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Load the data frames from the given path
    Parameters
    ----------
    data_path : str
        Path of ADS
    min_max_data : str
        Path of min max values of each column data
    coeff_data : str
        Coefficient data from the model

    Returns
    -------
    [pd.DataFrame, pd.DataFrame, pd.DataFrame]
        Returns dataframe for respective files
    """

    return (
        pd.read_excel(data_path),
        pd.read_excel(min_max_data),
        pd.read_excel(coeff_data),
        # pd.read_excel(price_path),
    )


def load_input_data(
    input_data_json: dict,
) -> [
    pd.DataFrame,
    pd.DataFrame,
    pd.DataFrame,
    pd.DataFrame,
    pd.DataFrame,
    pd.DataFrame,
    pd.DataFrame,
]:
    """Input data given by the user

    Parameters
    ----------
    "Config",                   #0
    "SKU Activation",           #1
    "Demand Constraint",        #2
    'Bounds',                    #3
    "CG Price Ladder",           #4
    "MATERIAL Price Ladder",     #5
    "COGS Per Unit"]             #6


    input_data_json : str
        Path of the file

    Returns
    -------
    [pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]
        Returns dataframe for respective files
    """
    input_df = {name: pd.DataFrame(records) for name, records in input_data_json.items()}
    sku_to_run_df = input_df['SKU Activation']
    sku_yes = sku_to_run_df[sku_to_run_df["RUN_OPTIMISER"] == "Yes"][
        material_group
    ]

    bounds_df = input_df['Bounds']
    cg_ladder_df = input_df['CG Price Ladder']
    material_ladder_df = input_df['MATERIAL Price Ladder']
    cogs_df = input_df['COGS Per Unit']

    bounds_df = bounds_df[bounds_df[material_group].isin(sku_yes)]
    cg_ladder_df = cg_ladder_df[cg_ladder_df[material_group].isin(sku_yes)]
    material_ladder_df = material_ladder_df[
        material_ladder_df[material_group].isin(sku_yes)
    ]

    config_df = input_df['Config']
    config_dict = config_df.set_index(["Parameter"])["Value"].to_dict()
    demand_drop = config_dict["Quantity Demand Drop%"]

    demand_constraint_df = input_df['Demand Constraint']

    if demand_drop == "Yes":

        demand_constraint_df = demand_constraint_df[
            demand_constraint_df[material_group].isin(sku_yes)
        ]
    else:
        demand_constraint_df[demand_drop_pct] = "off"

    activate_cg_ladder = config_dict["Activate CG Price Ladder"]
    activate_material_ladder = config_dict["Activate MATERIAL Price Ladder"]

    if activate_cg_ladder == "No":
        cg_ladder_df[price_ladder[2]] = 0

    if activate_material_ladder == "No":
        material_ladder_df[price_ladder[2]] = 0

    return (
        bounds_df,
        cg_ladder_df,
        material_ladder_df,
        demand_constraint_df,
        config_df,
        sku_to_run_df,
        cogs_df,
    )
