import numpy as np
from codes_idn.constants import (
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
        net_gm_ex = []
        net_rev_ex = []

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

            rev_ex = (
                preds
                - additonal_data[i][
                    :, additonal_data_required[foc_sales_qty]
                ]
            ) * (price_full.reshape(-1)) * additonal_data[i][
                    :, additonal_data_required["Exchange_Rate_CHF"]
                ]

            gm = rev + (
                preds
                * additonal_data[i][
                    :, additonal_data_required["COGS_per_unit"]
                ]
            )

            gm_ex = rev_ex + (
                preds
                * additonal_data[i][
                    :, additonal_data_required["COGS_per_unit"]
                ] * additonal_data[i][
                    :, additonal_data_required["Exchange_Rate_CHF"]
                ]
            )

            net_rev.append(rev.sum())
            net_rev_ex.append(rev_ex.sum())

            net_gm.append(gm.sum())
            net_gm_ex.append(gm_ex.sum())

        return net_rev, net_gm,net_rev_ex,net_gm_ex

    return simulation_function
