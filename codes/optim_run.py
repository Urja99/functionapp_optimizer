import datetime

import numpy as np
import pandas as pd
import xlwings as xw
from scipy.optimize import (
    NonlinearConstraint,
    differential_evolution,
    minimize,
)

# from codes.constants import (
#     coeff_data,
#     data_path,
#     log_columns,
#     no_transform,
#     min_max_columns,
#     min_max_data,
#     negative_columns,
#     package,
#     template_path,
#     material,
#     brand,
#     material_group,
#     customer_group,
#     user_cogs,
#     reference,
#     demand_drop_pct,
#     average_price,
#     price_ladder,
#     price
# )
# from codes.optim_constraints import (
#     create_non_linear_constraint,
#     generate_constraints_and_bounds,
# )

# from codes.optim_input import load_input_data, load_static_data
# from codes.optim_objective import generate_obj_function
# from codes.optim_output import (
#     write_dataframe_to_excel,
#     write_dataframe_to_excel_with_slicers,
# )
# from codes.optim_transform import get_optim_transform, process_data
# from codes.optim_utils import (
#     generate_samples_from_linear_constraint,
#     predict_total_quantity,
# )
# from codes.simulation_run import generate_simulation_function

# import shutil


def run_optimization(input_data_json: str, country_code: str) -> None:
    """Main function to run optimization
    Parameters
    ----------
    input_file_path : str
        Input file location
        country_code : str
        Country code (IDN or TH) to select config
    """
    # print('import shutil start')
    # import shutil
    # # print('import shutil success')
    # if country_code=="IDN":
    #     shutil.copyfile("codes/constants_indonesia.py", "codes/constants.py")
    # elif country_code=="TH":
    #     shutil.copyfile("codes/constants_thailand.py", "codes/constants.py")
    # elif country_code=="HK":
    #     shutil.copyfile("codes/constants_hk.py", "codes/constants.py")
    
    from codes.constants import (
        coeff_data,
        data_path,
        log_columns,
        no_transform,
        min_max_columns,
        min_max_data,
        negative_columns,
        package,
        template_path,
        material,
        brand,
        material_group,
        customer_group,
        user_cogs,
        reference,
        demand_drop_pct,
        average_price,
        price_ladder,
        price
    )
    from codes.optim_constraints import (
        create_non_linear_constraint,
        generate_constraints_and_bounds,
    )

    from codes.optim_input import load_input_data, load_static_data
    from codes.optim_objective import generate_obj_function
    from codes.optim_output import (
        write_dataframe_to_excel,
        write_dataframe_to_excel_with_slicers,
    )
    from codes.optim_transform import get_optim_transform, process_data
    from codes.optim_utils import (
        generate_samples_from_linear_constraint,
        predict_total_quantity,
    )
    from codes.simulation_run import generate_simulation_function

    
    
    data_df, min_max_df, coeff_df = load_static_data(
        data_path, min_max_data, coeff_data
    )

    (
        bounds_df,
        cg_ladder_df,
        material_ladder_df,
        demand_constraint_df,
        config_df,
        sku_to_run_df,
        cogs_df,
    ) = load_input_data(input_data_json)

    brand_df = data_df[[brand,material]]
    brand_df.drop_duplicates(inplace=True)

    cogs_dict = (
        cogs_df.groupby(material)
        .apply(
            lambda group: group.set_index(customer_group)[
                user_cogs[1]
            ].to_dict()
        )
        .to_dict()
    )
    coeff_df, transformed_df = process_data(data_df.copy(), coeff_df.copy())
    final_result_df = pd.DataFrame()
    comments_df = pd.DataFrame()

    for SKU in material_ladder_df[material_group].unique():
        print(SKU)
        sku_filtered_bounds_df = bounds_df[bounds_df[material_group] == SKU]
        sku_filtered_cg_ladder_df = cg_ladder_df[
            cg_ladder_df[material_group] == SKU
        ]
        sku_filtered_material_ladder_df = material_ladder_df[
            material_ladder_df[material_group] == SKU
        ]
        materials_list = sku_filtered_material_ladder_df[material].to_list()
        refernce_material = sku_filtered_material_ladder_df[
            reference[1]
        ].unique()[0]
        if refernce_material in materials_list:
            materials_list.remove(refernce_material)
            materials_list.insert(0, refernce_material)
        material_price_ladder = sku_filtered_material_ladder_df.set_index(
            [material]
        )[price_ladder[2]].to_dict()
        reference_result = pd.DataFrame()
        # print(materials_list)
        for MATERIAL in materials_list:
            print(MATERIAL)
            demand_drop = demand_constraint_df.loc[
                demand_constraint_df[material] == MATERIAL,
                demand_drop_pct,
            ].values[0]
            (
                intercept,
                vars_to_optim,
                price_index,
                coeff_list,
                additonal_data_required,
                additonal_data,
                model_data,
                cg_order,
            ) = get_optim_transform(
                transformed_df.copy(),
                coeff_df.copy(),
                min_max_df,
                min_max_columns,
                log_columns,
                no_transform,
                negative_columns,
                MATERIAL,
                cogs_dict,
            )
            filtered_bounds_df = sku_filtered_bounds_df[
                sku_filtered_bounds_df[material] == MATERIAL
            ]
            filtered_cg_ladder_df = sku_filtered_cg_ladder_df[
                sku_filtered_cg_ladder_df[material] == MATERIAL

            ]

            initial_prices = filtered_bounds_df.sort_values([customer_group])[
                average_price
            ].to_numpy()

            for i in range(len(initial_prices)):
                model_data[i][:, price_index] = -1 * np.log1p(initial_prices[i])

            initial_total_quantity = predict_total_quantity(

                model_data.copy(), coeff_list, intercept

            )

            obj_func = generate_obj_function(
                price_index,
                model_data.copy(),
                coeff_list,
                intercept,
                additonal_data,
                additonal_data_required,

            )

            non_lin = 0

            if demand_drop != "off":

                ineq_cons_func = create_non_linear_constraint(

                    price_index,

                    model_data.copy(),

                    coeff_list,

                    intercept,

                    demand_drop,

                    initial_total_quantity,

                )

                non_lin = NonlinearConstraint(ineq_cons_func, [0], np.inf)



            lin, bounds, og_bounds, comments = generate_constraints_and_bounds(

                filtered_cg_ladder_df.copy(),

                filtered_bounds_df.copy(),

                cg_order,

                reference_result.copy(),

                material_price_ladder[MATERIAL],

            )

            if non_lin == 0:

                cons = lin

            else:

                cons = lin + (non_lin,)



            POP_SIZE = 100

            init = generate_samples_from_linear_constraint(

                POP_SIZE, cons, bounds, seed=1234

            )

            if type(init) != np.ndarray:

                print(f"Removing Material constraints for {MATERIAL}")

                comments["Comments"] = comments["Comments"] + comments[

                    material

                ].apply(lambda x: f". Removing Material constraints for {x}")

                init = generate_samples_from_linear_constraint(

                    POP_SIZE, cons, og_bounds, seed=1234

                )

                if type(init) == np.ndarray:

                    bounds = og_bounds

                else:

                    print(f"Removing Demand constraints for {MATERIAL}")

                    comments["Comments"] = comments["Comments"] + comments[

                        material

                    ].apply(lambda x: f". Removing Demand constraints for {x}")

                    init = generate_samples_from_linear_constraint(

                        POP_SIZE, lin, bounds, seed=1234

                    )

                    if type(init) == np.ndarray:

                        cons = lin

                    else:

                        print(

                            f"Removing Material and Demand constraints for {MATERIAL}"

                        )

                        comments["Comments"] = comments["Comments"] + comments[

                            material

                        ].apply(

                            lambda x: f". Removing Material and Demand constraints for {x}"

                        )

                        init = generate_samples_from_linear_constraint(

                            POP_SIZE, lin, og_bounds, seed=1234

                        )

                        if type(init) == np.ndarray:

                            cons = lin

                            bounds = og_bounds

                        else:

                            # try with the demand cons , material cons and remove the cg cons

                            print(f"Infeasible Solution skipping Optimization")

                            comments["Comments"] = comments[

                                "Comments"

                            ] + comments[material].apply(

                                lambda x: f". Infeasible Solution skipping Optimization"

                            )



                            simu_function = generate_simulation_function(

                                price_index,

                                model_data.copy(),

                                coeff_list,

                                intercept,

                                additonal_data,

                                additonal_data_required,

                            )



                            initial_rev, initial_gm,initial_rev_ex,initial_gm_ex = simu_function(

                                initial_prices

                            )



                            result_df = pd.DataFrame(

                                {

                                    "CUSTOMER_GROUP": cg_order,

                                    "lb": bounds.lb,

                                    "ub": bounds.ub,

                                    "original price": initial_prices,

                                    # "minimize": result.x,

                                    "de": initial_prices,

                                    "Initial Quantity": initial_total_quantity,

                                    "New Quantity": initial_total_quantity,

                                    "Initial Revenue": initial_rev,

                                    "Recommeded Revenue": initial_rev,

                                    "Initial Revenue (CHF)": initial_rev_ex,

                                    "Recommeded Revenue (CHF)": initial_rev_ex,

                                    "Initial GM": initial_gm,

                                    "Recommeded GM": initial_gm,

                                    "Initial GM (CHF)": initial_gm_ex,

                                    "Recommeded GM (CHF)": initial_gm_ex,

                                }

                            )



                            result_df[material] = MATERIAL



                            result_df = result_df[

                                [material]

                                + [

                                    col

                                    for col in result_df.columns

                                    if col != material

                                ]

                            ]



                            if MATERIAL == refernce_material:

                                reference_result = result_df.copy()



                            final_result_df = pd.concat(

                                [final_result_df, result_df], ignore_index=True

                            )



                            comments_df = pd.concat(

                                [comments_df, comments], ignore_index=True

                            )



                            continue

            result = minimize(

                obj_func,

                bounds=bounds,

                constraints=cons,

                x0=init[0],

                # disp=True,

            )

            # Global variable to track iteration count

            iteration_count = 0

            result_de = differential_evolution(

                obj_func,

                bounds=bounds,

                strategy="best1bin",

                mutation=(0.5, 1.9),

                maxiter=10000,

                popsize=POP_SIZE,

                tol=1e-9,

                recombination=0.7,

                seed=1122,

                constraints=cons,

                init=init,

                # callback=callback,

                disp=False,

            )

            print(result_de)

            print(result)

            x = result_de.x

            for i in range(len(x)):

                model_data[i][:, price_index] = -1 * np.log1p(x[i])



            new_quant = predict_total_quantity(

                model_data, coeff_list, intercept

            )



            simu_function = generate_simulation_function(

                price_index,

                model_data.copy(),

                coeff_list,

                intercept,

                additonal_data,

                additonal_data_required,

            )



            initial_rev, initial_gm, initial_rev_ex, initial_gm_ex = simu_function(initial_prices)



            recommend_rev, recommend_gm, recommend_rev_ex, recommend_gm_ex  = simu_function(result_de.x)



            result_df = pd.DataFrame(

                {

                    "CUSTOMER_GROUP": cg_order,

                    "lb": bounds.lb,

                    "ub": bounds.ub,

                    "original price": initial_prices,

                    # "minimize": result.x,

                    "de": result_de.x,

                    "Initial Quantity": initial_total_quantity,

                    "New Quantity": new_quant,

                    "Initial Revenue": initial_rev,

                    "Recommeded Revenue": recommend_rev,

                    "Initial Revenue (CHF)":initial_rev_ex,

                    "Recommeded Revenue (CHF)": recommend_rev_ex,

                    "Initial GM": initial_gm,

                    "Recommeded GM": recommend_gm,

                    "Initial GM (CHF)": initial_gm_ex,

                    "Recommeded GM (CHF)": recommend_gm_ex,

                }

            )



            result_df[material] = MATERIAL



            result_df = result_df[

                [material]

                + [col for col in result_df.columns if col != material]

            ]



            if MATERIAL == refernce_material:

                reference_result = result_df.copy()



            final_result_df = pd.concat(

                [final_result_df, result_df], ignore_index=True

            )



            comments_df = pd.concat([comments_df, comments], ignore_index=True)



    # final_result_df

    timestamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")

    final_result_df = pd.merge(brand_df, final_result_df, on=material)



    # No GM Change Post Procressing

    for index, row in final_result_df.iterrows():

        if row["Recommeded GM"] < row["Initial GM"]:

            # Update values in `df`

            final_result_df.at[index, "de"] = row["original price"]

            final_result_df.at[index, "New Quantity"] = row["Initial Quantity"]

            final_result_df.at[index, "Recommeded Revenue"] = row[

                "Initial Revenue"

            ]

            final_result_df.at[index, "Recommeded Revenue (CHF)"] = row[

                "Initial Revenue (CHF)"

            ]

            final_result_df.at[index, "Recommeded GM"] = row["Initial GM"]

            final_result_df.at[index, "Recommeded GM (CHF)"] = row["Initial GM (CHF)"]



            # Update corresponding comments in `comments_df`

            mask = (comments_df[material] == row[material]) & (

                comments_df[customer_group] == row[customer_group]

            )

            if mask.any():

                comments_df.loc[mask, "Comments"] = (

                    comments_df.loc[mask, "Comments"]

                    + " | No Price Change Recommended"

                )

            print("No Price Change Recommended")



    new_coeff_df = coeff_df[

        [material, customer_group, price]

    ].drop_duplicates()



    final_result_df = pd.merge(

        final_result_df, new_coeff_df, on=[material, customer_group]

    )



    final_result_df["Elasticity Category"] = np.select(

        [

            final_result_df[price] > 1.5,

            final_result_df[price].between(0.5, 1.5),

            final_result_df[price] < 0.5,

        ],

        ["Highly Elastic", "Moderately Elastic", "Inelastic"],

        default="",

    )



    final_result_df[price] = -1 * final_result_df[price]



    final_result_df["% Price Change"] = (

        final_result_df["de"] / final_result_df["original price"] - 1

    )



    final_result_df["Price Reccomendation"] = np.select(

        [

            final_result_df["de"] > final_result_df["original price"],

            final_result_df["de"] < final_result_df["original price"],

            final_result_df["de"] == final_result_df["original price"],

        ],

        ["Price Increase", "Price Decrease", "No Change"],

        default="No Change",

    )



    final_result_df["% Quantity Change"] = (

        final_result_df["New Quantity"] / final_result_df["Initial Quantity"]

        - 1

    )

    final_result_df["% Revenue Change"] = (

        final_result_df["Recommeded Revenue"]

        / final_result_df["Initial Revenue"]

        - 1

    )

    final_result_df["% Revenue Change (CHF)"] = (

        final_result_df["Recommeded Revenue (CHF)"]

        / final_result_df["Initial Revenue (CHF)"]

        - 1

    )

    final_result_df["% GM Change"] = (

        final_result_df["Recommeded GM"] / final_result_df["Initial GM"] - 1

    )

    final_result_df["% GM Change (CHF)"] = (

        final_result_df["Recommeded GM (CHF)"] / final_result_df["Initial GM (CHF)"] - 1

    )



    # Formatting Currency and Percentage Columns



    final_brand_agg = final_result_df.groupby(brand).agg(

                                                        Initial_Quantity = ("Initial Quantity",'sum'),

                                                        New_Quantity = ("New Quantity",'sum'),

                                                        Initial_Revenue = ("Initial Revenue",'sum'),

                                                        Recommeded_Revenue = ("Recommeded Revenue",'sum'),

                                                        Initial_GM = ("Initial GM",'sum'),

                                                        Recommeded_GM = ("Recommeded GM",'sum'),

                                                        ).reset_index()

    all_brand = {}

    all_brand[brand] = 'ALL'

    for i in set(final_brand_agg.columns)-{brand}:

        all_brand[i] = final_brand_agg[i].sum()

    final_brand_agg = pd.concat([final_brand_agg,pd.DataFrame([all_brand])],ignore_index=True)

    final_brand_agg["% Quantity Change"] = (final_brand_agg["New_Quantity"] / final_brand_agg["Initial_Quantity"]- 1)

    final_brand_agg["% Revenue Change"] = (final_brand_agg["Recommeded_Revenue"]/ final_brand_agg["Initial_Revenue"]- 1

    )

    final_brand_agg["% GM Change"] = (

        final_brand_agg["Recommeded_GM"] / final_brand_agg["Initial_GM"] - 1

    )



    # currency_cols = [price,"lb","ub","original price","de","Initial Revenue","Recommeded Revenue","Initial GM","Recommeded GM","Initial_Quantity","New_Quantity","Initial_Revenue","Recommeded_Revenue","Initial_GM" ,"Recommeded_GM"]

    # percent_cols = ["% Price Change","% Quantity Change","% Revenue Change","% GM Change"]



    # for col in currency_cols:

    #     if col in final_result_df.columns:

    #         final_result_df[col] = final_result_df[col]

    #     if col in final_brand_agg.columns:

    #         final_brand_agg[col] = final_brand_agg[col]



    # for col in percent_cols:

    #     if col in final_result_df.columns:

    #         final_result_df[col] = final_result_df[col]

    #     if col in final_brand_agg.columns:

    #         final_brand_agg[col] = final_brand_agg[col]



    final_result_df = final_result_df[

        [

            brand,

            material,

            customer_group,

            price,

            "Elasticity Category",

            "lb",

            "ub",

            "original price",

            "de",

            "% Price Change",

            "Price Reccomendation",

            "Initial Quantity",

            "New Quantity",

            "% Quantity Change",

            "Initial Revenue",

            "Recommeded Revenue",

            "Initial Revenue (CHF)",

            "Recommeded Revenue (CHF)",

            "% Revenue Change",

            "% Revenue Change (CHF)",

            "Initial GM",

            "Recommeded GM",

            "Initial GM (CHF)",

            "Recommeded GM (CHF)",

            "% GM Change",

            "% GM Change (CHF)"

        ]

    ]



    data_dict = {

        "Output Data": final_result_df,

        "Bounds": bounds_df,

        "Comments": comments_df,

        "CG Price Ladder": cg_ladder_df,

        "MATERIAL Price Ladder": material_ladder_df,

        "Demand Constraint": demand_constraint_df,

        "SKU Activation": sku_to_run_df,

        "COGS Per Unit": cogs_df,

        "Config": config_df,

    }


    try:
       # app = xw.App(visible=False)
        print("Excel is available on this system.")
        app.quit()  # Close the app after testing
        # write_dataframe_to_excel_with_slicers(
        #     template_path,
        #     f"./Outputs/Optimization_results_{timestamp}.xlsx",
        #     data_dict,
        # )
    except Exception as e:  # Catch all exceptions:
        print("Excel is not available or there was an issue starting it.")
        # write_dataframe_to_excel(
        #     template_path,
        #     f"./Outputs/Optimization_results_{timestamp}.xlsx",
        #     data_dict,
        # )
    return data_dict

