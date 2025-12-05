from collections import OrderedDict

import numpy as np
import pandas as pd

from codes_idn.optim_utils import (
    apply_log1p,
    apply_min_max_data,
    apply_negative_impact,
)

from codes_idn.constants import (
    price,
    sales_qty,
    material,
    customer_group,
    foc_sales_qty,
    cogs,
    list_price,
    overall_discount,
    ex_rate
)


def process_data(data_df, coeff_df):
    coeff_df.columns = [
        col.split("beta_")[1] if col.startswith("beta_") else col
        for col in coeff_df.columns
    ]

    coeff_df.drop(["Intercept"], axis=1, inplace=True)

    data_df = data_df[data_df[sales_qty] != 0]

    transformed_df = data_df.sort_values([material,customer_group])

    transformed_df["CUSTOMER_GROUP_ACTUAL"] = transformed_df[
        customer_group
    ].apply(
        lambda x: (
            x[:-1]
            if isinstance(x, str) and x[-1] in ("1", "2", "3", "4")
            else x
        )
    )

    transformed_df["COGS_per_unit"] = np.where(
        transformed_df[sales_qty] != 0,
        transformed_df[cogs] / transformed_df[sales_qty],
        0,
    )

    return coeff_df, transformed_df


def get_optim_transform(
    transformed_df,
    coeff_df,
    min_max_df,
    min_max_columns,
    log_columns,
    no_transform,
    negative_columns,
    MATERIAL,
    cogs_dict,
):
    filtered_data_df = transformed_df[
        (transformed_df[material] == MATERIAL)
        # & (transformed_df["CUSTOMER_GROUP"].isin(CUSTOMER_GROUP))
    ]

    filtered_coeff_df = coeff_df[
        (coeff_df[material] == MATERIAL)
        # & (coeff_df["CLUSTER"].isin(CUSTOMER_GROUP))
    ]

    temp = pd.merge(
        filtered_data_df[[customer_group]],
        filtered_coeff_df[["CLUSTER", "e_intercept"]],
        left_on=customer_group,
        right_on="CLUSTER",
    )

    temp["CUSTOMER_GROUP_ACTUAL"] = temp[customer_group].apply(
        lambda x: (
            x[:-1]
            if isinstance(x, str) and x[-1] in ("1", "2", "3", "4")
            else x
        )
    )

    intercept = [
        group["e_intercept"].to_numpy()
        for _, group in temp.groupby(["CUSTOMER_GROUP_ACTUAL"])
    ]

    filtered_coeff_df = filtered_coeff_df.sort_values(
        [material, customer_group]
    )  # remove

    coeff_mean_df = (
        filtered_coeff_df.groupby([material, customer_group])
        .mean(numeric_only=True)  # Ensures only numeric columns are included
        .dropna(axis=1, how="all")  # Drop columns with all NaN values
        .fillna(0)  # Replace remaining NaN values with 0
    )

    # Drop the 'e_intercept' column if it exists
    coeff_mean_df = coeff_mean_df.drop(
        columns=["e_intercept"], errors="ignore"
    )

    vars_to_optim = list(coeff_mean_df.columns)

    price_index = vars_to_optim.index(price)

    coeff_list = []
    for idx, row in coeff_mean_df.iterrows():
        coeff_list.append(list(row.values))

    min_max_data = (
        filtered_data_df.groupby([material, "CUSTOMER_GROUP_ACTUAL"])
        .apply(lambda x: apply_min_max_data(x, min_max_df, min_max_columns))
        .reset_index(drop=True)
    )

    log_data = apply_log1p(min_max_data.copy(), log_columns,no_transform)

    final_data = apply_negative_impact(log_data.copy(), negative_columns)
    final_data = final_data[vars_to_optim + ["CUSTOMER_GROUP_ACTUAL"]]

    model_data = [
        values[vars_to_optim].to_numpy()
        for _, values in final_data.groupby("CUSTOMER_GROUP_ACTUAL")
    ]

    cg_order = sorted(list(filtered_data_df["CUSTOMER_GROUP_ACTUAL"].unique()))

    def fetch_cogs(row):
        return cogs_dict[row[material]][row["CUSTOMER_GROUP_ACTUAL"]]

    filtered_data_df["COGS_per_unit"] = filtered_data_df.apply(
        fetch_cogs, axis=1
    )

    additonal_data_required = OrderedDict(
        [
            (list_price, 0),
            ("COGS_per_unit", 1),
            (overall_discount, 2),
            (foc_sales_qty, 3),
            (ex_rate,4)
        ]
    )

    additonal_data = [
        values[additonal_data_required.keys()].to_numpy()
        for _, values in filtered_data_df.groupby("CUSTOMER_GROUP_ACTUAL")
    ]

    return (
        intercept,
        vars_to_optim,
        price_index,
        coeff_list,
        additonal_data_required,
        additonal_data,
        model_data,
        cg_order,
    )
