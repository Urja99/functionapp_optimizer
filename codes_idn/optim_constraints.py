import numpy as np
import pandas as pd
from scipy.optimize import Bounds, LinearConstraint
from codes_idn.constants import (
    price_ladder,
    material,
    reference,
    customer_group,
    average_price,
    lower_bound,
    upper_bound
)

def generate_constraints_and_bounds(
    df: pd.DataFrame,
    filtered_bounds_df: pd.DataFrame,
    customer_group_order: list,
    reference_result: pd.DataFrame,
    multiplier: float,
) -> [tuple, Bounds, Bounds]:
    """Function to generate constraints and bounds

    Parameters
    ----------
    df : pd.DataFrame
        cg_ladder_df
    filtered_bounds_df : pd.DataFrame
        Bounds dataframe
    customer_group_order : list
        Order of the customer group
    reference_result : pd.DataFrame
        Optimization result of the reference material
    multiplier : float
        material_price_ladder

    Returns
    -------
    [Tuple, Bounds, Bounds]
        Constraints and required bounds
    """
    df.sort_values([average_price], ascending=False, inplace=True)
    filtered_df = df.copy()
    matrix = []
    reference_group = filtered_df[reference[0]].iloc[0]

    for _, row in filtered_df.iterrows():
        if row[customer_group] == reference_group:
            continue

        row_values = []
        for group in customer_group_order:
            if group == reference_group:
                row_values.append(
                    (1 + row[price_ladder[2]])
                    * np.sign(row[price_ladder[2]])
                    * -1
                )
            elif group == row[customer_group]:
                row_values.append(
                    1 if row[price_ladder[2]] >= 0 else -1
                )
            else:
                row_values.append(0)
        matrix.append(row_values)
    matrix_np = np.array(matrix)
    constraints = []
    for group in matrix_np:
        constraint = LinearConstraint(group, [0], [np.inf])
        constraints.append(constraint)

    constraints = tuple(constraints)
    # Till above constraints are done, from this line below we deal with bounds
    filtered_bounds_df.sort_values([customer_group], inplace=True)
    # Original bounds are formulated here
    og_bounds = Bounds(
        filtered_bounds_df[lower_bound[3]].to_numpy(),
        filtered_bounds_df[upper_bound[3]].to_numpy(),
    )
    if multiplier == 0 or reference_result.empty:

        # print(f"Final Bounds are\n{initial}")
        comments = filtered_bounds_df[
            [
                material,
                customer_group,
            ]
        ]

        comments["Comments"] = "No Change in Bounds"
        # print(comments)
        return constraints, og_bounds, og_bounds, comments
    # New bounds are formulated here
    # Step 1
    result_df = filtered_bounds_df.merge(
        reference_result,
        left_on=[material,customer_group],
        right_on=[material,customer_group],
        how="left",
    )
    # Step 2
    min_de = reference_result["de"].min()
    max_de = reference_result["de"].max()
    min_de = min_de * (1 + multiplier)
    max_de = max_de * (1 + multiplier)
    # Step 3
    result_df["new_de"] = result_df["de"] * (1 + multiplier)
    # Step 4
    if multiplier < 0:
        result_df["new_de"] = result_df["new_de"].fillna(min_de)
    elif multiplier > 0:
        result_df["new_de"] = result_df["new_de"].fillna(max_de)

    # Step 5
    if multiplier > 0:
        result_df["New Lower Bound"] = result_df.apply(
            lambda row: max(row[lower_bound[3]], row["new_de"]),
            axis=1,
        )

        result_df["New Upper Bound"] = result_df[upper_bound[3]]

        result_df["New Lower Bound"] = np.where(
            result_df["New Lower Bound"] > result_df["New Upper Bound"],
            result_df[lower_bound[3]],
            result_df["New Lower Bound"],
        )

    if multiplier < 0:
        result_df["New Upper Bound"] = result_df.apply(
            lambda row: min(row[upper_bound[3]], row["new_de"]),
            axis=1,
        )

        result_df["New Lower Bound"] = result_df[lower_bound[3]]

        result_df["New Upper Bound"] = np.where(
            result_df["New Upper Bound"] < result_df["New Lower Bound"],
            result_df[upper_bound[3]],
            result_df["New Upper Bound"],
        )

    result_df.sort_values([customer_group], inplace=True)

    # display(result_df)

    # New Bounds
    bounds = Bounds(
        result_df["New Lower Bound"].to_numpy(),
        result_df["New Upper Bound"].to_numpy(),
    )
    # Return Statements

    initial = result_df[
        [
            material,
            customer_group,
            lower_bound[3],
            upper_bound[3],
        ]
    ]
    final = result_df[
        [material, customer_group, "New Lower Bound", "New Upper Bound"]
    ]

    comments = pd.merge(initial, final, on=[material, customer_group])
    comments.columns = [
        material,
        customer_group,
        "Old Lower Bound",
        "Old Upper Bound",
        "New Lower Bound",
        "New Upper Bound",
    ]

    def calculate_change(row):
        # Check for changes in bounds and format the string accordingly
        changes = []
        if row["New Lower Bound"] != row["Old Lower Bound"]:
            changes.append(
                f"Lower bound changed from {round(row['Old Lower Bound'], 2)} to {round(row['New Lower Bound'], 2)}"
            )
        if row["New Upper Bound"] != row["Old Upper Bound"]:
            changes.append(
                f"Upper bound changed from {round(row['Old Upper Bound'], 2)} to {round(row['New Upper Bound'], 2)}"
            )
        if not changes:
            return "No Change"
        return ", ".join(changes)

    # Apply the function to calculate the changes
    comments["Comments"] = comments.apply(calculate_change, axis=1)
    comments = comments[[material, customer_group, "Comments"]]
    return constraints, bounds, og_bounds, comments


def create_non_linear_constraint(
    price_index: int,
    model_data: list,
    coeff_list: list,
    intercept: list,
    demand_drop: float,
    inital_total_quantity: np.ndarray,
):
    """Function to create non linear constraint

    Parameters
    ----------
    price_index : int
        index of price
    model_data : list
        data given by model
    coeff_list : list
        list of all the coefficients
    intercept : list
        intercepts given by model
    demand_drop : float
        demand drop as specified by the user
    inital_total_quantity : np.ndarray
        total quantity

    """

    def demand_constraint(price: list) -> np.ndarray:
        """Function to generate demand constraint

        Parameters
        ----------
        price : list
           List of prices

        Returns
        -------
        np.ndarray
            Non linear constraint
        """
        price_val = np.log1p(price)
        price_val = -1 * price_val

        calc_total_quantity = []
        for i in range(len(price)):

            price_array = np.full((model_data[i].shape[0], 1), price_val[i])

            model_data[i][:, price_index] = price_array[:, 0]

            preds = (
                np.exp((model_data[i] * coeff_list[i]).sum(axis=1))
                * intercept[i]
            )  # exp(sum(Bi *xi)) * e_intercept -> e^intercept * product(X^b)

            preds = preds.sum()

            calc_total_quantity.append(preds)
        calc_total_quantity = np.array(calc_total_quantity)
        # print(
        #     calc_total_quantity,
        #     calc_total_quantity - (1 - demand_drop / 100) * inital_total_quantity,
        # )
        return (
            calc_total_quantity
            - (1 - demand_drop / 100) * inital_total_quantity
        )

    return demand_constraint
