material="MATERIAL"
customer_group="CUSTOMER_GROUP"
price="PRICE"
time_period_columns=["WEEK_DATE",
                     "YEAR",
                     "MONTH"]
sales_qty="TOTAL_SALES_QTY"
net_sales_qty="TOTAL_NET_SALES_QTY"

discount_columns=["PRICE_DISCOUNT_PERCENTAGE",
                  "DISCOUNT_FLAG",
                  "FOC_FLAG",
                  "FOC_PERCENTAGE"]
foc_sales_qty="FOC_SALES_QTY"

holiday_columns=["NUMBER_OF_HOLIDAYS_IN_WEEK",
                 "HOLIDAY_FLAG"]
competitor_columns=["Competitor_1_PRICE",
                    "Competitor_2_PRICE",
                    "Competitor_3_PRICE",
                    "Competitor_4_PRICE",
                    "Competitor_5_PRICE",
                    "Competitor_6_PRICE",
                    "Competitor_7_PRICE",
                    "Competitor_8_PRICE",
                    "Competitor_9_PRICE",
                    "Competitor_10_PRICE"]
external_factors=["Temperature","INFLATION","GDP"]
seasonality_index=["SI_MATERIAL_MONTH","SI_MATERIAL_CG_MONTH"]
cogs="COGS"
ex_rate = "Exchange_Rate_CHF"
overall_discount="OVERALL_DISCOUNT"
misc_flags=["misc_rise","misc_dip"]
list_price="LIST_PRICE"
brand="BRAND"

## input template columns

material_group="MATERIAL_GROUP"
reference=["Reference Customer Group", "Reference Material"]
demand_drop_pct="Demand Drop"
average_price="Average Price"

lower_bound=["Current Lower Bound",
              "Absolute Lower Bound",
              "%Lower Bound",
              "Effective Lower Bound",]

upper_bound=[
        "Current Upper Bound",
        "Absolute Upper Bound",
        "%Upper Bound",
        "Effective Upper Bound"]

price_ladder=["Price Ladder",
"User Price Ladder",
"Effective Price Ladder"]


user_cogs=["User COGS Per Unit",
           "Effective COGS Per Unit"]

# input template sheets

sheet_names=["Config",                   #0
             "SKU Activation",           #1
             "Demand Constraint",        #2
            'Bounds',                    #3
            "CG Price Ladder",           #4
            "MATERIAL Price Ladder",     #5
            "COGS Per Unit"]             #6

## min max data columns
sku="SKU"
variable="Variable"
maximum="Max"
minimum="Min"

min_max_columns = [
    "FOC_SALES_QTY",
    "SEASONALITY_MxCG",
    "Competitor_1_PRICE",
    "Competitor_2_PRICE",
    "Competitor_3_PRICE",
    "Competitor_4_PRICE",
    "Competitor_5_PRICE",
    "Competitor_6_PRICE",
    "Competitor_7_PRICE",
    "Competitor_8_PRICE",
    "Competitor_9_PRICE",
    "Competitor_10_PRICE",
    "Competitor_11_PRICE",
]
# Columns where min-max transformation is applied
log_columns = min_max_columns + [
    "PRICE",
    "SIG_HOLIDAY_FLAG",
    "SIG_PANTRY_FLAG",
    "MISC_FLAG",
]


no_transform=[cogs,ex_rate]

# Columns where log transformation is applied
# log_columns = min_max_columns + [price] + [holiday_columns[1]] + discount_columns[1:3]


# Columns with negative effect
negative_columns = ["PRICE", "PANTRY_LOADING"]

data_path = (
    "./static_input/Market/Thailand/ADS_STL_MxCG_20241220_Sig_Holiday_pantry_Flags_v3.xlsx"
)
min_max_data = "./static_input/Market/Thailand/min_max_data.xlsx"
coeff_data = "./static_input/Market/Thailand/coeffs.xlsx"
template_path = "./static_input/Market/Thailand/Optimizer Output Template.xlsx"
# package = "openpyxl"
package = "xlwings"
# Here
# output_path = "Outputs/optimization_demand_material_cons - updated1.xlsx"
