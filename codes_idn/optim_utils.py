import numpy as np
import pandas as pd
from scipy.optimize import minimize
from codes_idn.constants import (
    material,customer_group,maximum,minimum,variable
)

def predict_total_quantity(model_data, coeff_list, intercept):
    calc_total_quantity = []
    for i in range(len(model_data)):
        preds = (
            np.exp((model_data[i] * coeff_list[i]).sum(axis=1)) * intercept[i]
        ).sum()  # exp(sum(Bi *xi)) * e_intercept -> e^intercept * product(X^b)

        calc_total_quantity.append(preds)
    calc_total_quantity = np.array(calc_total_quantity)

    return calc_total_quantity


# Callback function to print every 10 iterations
def callback(xk, convergence):
    global iteration_count
    iteration_count += 1
    if iteration_count % 10 == 0:
        print(
            f"Iteration {iteration_count}, Best solution so far: {xk}, Convergence: {convergence}"
        )


def apply_min_max_data(data, min_max_df, apply_columns=None):
    """
    Normalize specified numeric columns of the data using (value - min) / (max - min) based on min_max_df.
    Filters 'min_max_df' for a specific variable, then applies normalization.

    Parameters:
    - data: A DataFrame group
    - min_max_df: A DataFrame
    - apply_columns: A list of columns to apply normalization.

    Returns:
    - The modified data with normalized values.
    """

    group_a = data[material].iloc[0]
    group_b = data["CUSTOMER_GROUP_ACTUAL"].iloc[0]
    if apply_columns is None:
        return data  # If no columns to apply, return data unchanged

    # Iterate through specified columns to apply normalization
    for col in apply_columns:
        if col not in data.columns:  # Skip if column doesn't exist in the data
            continue

        # Filter min_max_df for this group and column (variable)
        filter_row = min_max_df[
            (min_max_df[material] == group_a)
            & (min_max_df[customer_group] == group_b)
            & (min_max_df[variable] == col)
        ]

        if not filter_row.empty:
            col_min = filter_row["Min"].values[0]
            col_max = filter_row["Max"].values[0]

            if col_max > col_min:  # Avoid division by zero
                # Normalize using (value - min) / (max - min)
                data[col] = (data[col] - col_min) / (col_max - col_min)
            else:
                # If max == min, set all values to 0 (no range)
                data[col] = 0.0

    return data


# def apply_log1p(data, apply_columns):
#     """
#     Applies the log1p transformation (log(1 + value)) to specified columns in a DataFrame.

#     Parameters:
#     - data: A pandas DataFrame.
#     - apply_columns: A list of column names where log1p should be applied.

#     Returns:
#     - A DataFrame with log1p applied to specified columns.
#     """
#     for col in apply_columns:
#         if col in data.columns:  # Check if the column exists
#             data[col] = np.log1p(data[col])
#         else:
#             print(f"Warning: Column '{col}' not found in DataFrame.")
#     return data




def apply_log1p(data, apply_columns=None, skip_columns=None):
    """
    Applies the log1p transformation (log(1 + value)) to specified columns in a DataFrame,
    while allowing some columns to be skipped.

    Parameters:
    ----------
    data : pd.DataFrame
        Input DataFrame
    apply_columns : list, optional
        List of columns to apply log1p. If None, applies to all numeric columns (except skip_columns).
    skip_columns : list, optional
        List of columns to skip transformation.

    Returns:
    -------
    pd.DataFrame
        DataFrame with log1p applied to specified columns.
    """

    if skip_columns is None:
        skip_columns = []

    if apply_columns is None:
        # Default: all numeric columns except skip_columns
        apply_columns = [
            col for col in data.select_dtypes(include=[np.number]).columns
            if col not in skip_columns
        ]

    for col in apply_columns:
        if col in data.columns:
            if col not in skip_columns:
                data[col] = np.log1p(data[col])
        else:
            print(f"Warning: Column '{col}' not found in DataFrame.")
    return data


def apply_negative_impact(data, apply_columns):
    """
    Applies the negative impact -1 * col to specified columns in a DataFrame.

    Parameters:
    - data: A pandas DataFrame.
    - apply_columns: A list of column names where negative should be applied.

    Returns:
    - A DataFrame with negative applied to specified columns.
    """
    for col in apply_columns:
        if col in data.columns:  # Check if the column exists
            data[col] = -1 * data[col]
        else:
            print(f"Warning: Column '{col}' not found in DataFrame.")
    return data


def generate_samples_from_linear_constraint(
    n, linear_constraint, bounds, seed
):
    """
    This functions generates sample spends which serves as initial points
    for the differential evolution algorithm

    Parameters
    ----------
    n :  int
            Number of samples to generate
    linear_constraint : LinearConstraint object
            Generate the samples based on the constraint
    bounds: np.array
            Lower and upper bounds for each touchpoint
    seed : int
            Random seed to generate samples in a reproducible manner
    """
    samples = []
    np.random.seed(seed)
    cur_count = 0

    attempts = 0  # Track total attempts
    max_attempts = 1000  # Set a limit on attempts

    while cur_count < n and attempts < max_attempts:
        attempts += 1
        x0 = np.random.uniform(bounds.lb, bounds.ub)
        # Define the optimization problem
        result = minimize(
            lambda x: 0,
            x0,
            constraints=linear_constraint,
            bounds=bounds,
            method="SLSQP",
        )
        # Extract the optimized solution
        sample = result.x
        if result.success:
            cur_count += 1
            samples.append(sample)
        else:
            # print("*")
            pass

    if not samples:
        return "*"
    return np.array(samples)
