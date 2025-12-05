import azure.functions as func
import logging
import json
import numpy as np
import pandas as pd
# You must ensure that your 'codes' module is available in the deployment package
# so this import works correctly in the Azure environment.

# This defines the Function App and sets the default authentication level.
app = func.FunctionApp(http_auth_level=func.AuthLevel.FUNCTION)

@app.route(route="run_optimizer", methods=["POST"])
def run_optimizer(req: func.HttpRequest) -> func.HttpResponse:
    """
    This HTTP-triggered function receives JSON data in the request body,
    runs the optimization process, and returns the result.
    """
    logging.info('Python HTTP trigger for optimizer received a request.')

    # 1. Get JSON data from the incoming request from FastAPI
    try:
        json_data = req.get_json()
        country_code = req.params.get('country_code') 
        if country_code=="TH":
            from codes_th.optim_run import run_optimization
        elif country_code=="IDN":
            from codes_idn.optim_run import run_optimization
    except ValueError:
        return func.HttpResponse(
             "Error: Invalid JSON format in the request body.",
             status_code=400
        )

    if not json_data:
        return func.HttpResponse(
             "Error: Request body cannot be empty.",
             status_code=400
        )

    try:
        # 2. Call your core optimization logic with the received data
        result = run_optimization(json_data,country_code)
        print(f"country code issss: {country_code}")
        print (f"result",result)
        json_ready_dict = {}
        for key, df in result.items():
            if isinstance(df, pd.DataFrame):
                cleaned_df = df.replace({np.nan :'None'})
                json_ready_dict[key] = cleaned_df.to_dict(orient='records')
            else:
                json_ready_dict[key] = df


        final_json_string = json.dumps(json_ready_dict, indent=4)


        #result_final = result.to_json(orient= "records")
        # 3. Return the result as a JSON response
        # Ensure the 'result' from your function is serializable (e.g., a dict or list)
        #response_body = json.dumps(result_final, indent=4)
        print('code run successfully')
        return func.HttpResponse(
            body=final_json_string,
            status_code=200,
            mimetype="application/json"
        )
    except Exception as e:
        # Log the full exception for debugging
        logging.error(f"An error occurred during optimization: {e}", exc_info=True)
        print(f"error is {e}")
        # Return a generic error message to the client
        return func.HttpResponse(
            f"An internal server error occurred during optimization. {e}",
            status_code=500
        )
