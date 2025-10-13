import numpy as np
from codes.constants import (
    foc_sales_qty
)

def generate_simulation_function(
    price_index,
    model_data,
    coeff_list,
    intercept,
    additonal_data,
    additonal_data_required,
):

    def simulation_function(price):
        price_val = np.log1p(price)
        price_val = -1 * price_val

        net_gm = []
        net_rev = []

        for i in range(len(price)):

            price_array = np.full((model_data[i].shape[0], 1), price_val[i])

            model_data[i][:, price_index] = price_array[:, 0]

            preds = (
                np.exp((model_data[i] * coeff_list[i]).sum(axis=1))
                * intercept[i]
            )  # exp(sum(Bi *xi)) * e_intercept -> e^intercept * product(X^b)

            price_full = np.full((model_data[i].shape[0], 1), price[i])

            rev = (
                preds
                - additonal_data[i][
                    :, additonal_data_required[foc_sales_qty]
                ]
            ) * (price_full.reshape(-1))

            gm = rev + (
                preds
                * additonal_data[i][
                    :, additonal_data_required["COGS_per_unit"]
                ]
            )

            net_rev.append(rev.sum())

            net_gm.append(gm.sum())

        return net_rev, net_gm

    return simulation_function
