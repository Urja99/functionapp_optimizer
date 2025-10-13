
import json
from codes.optim_run import run_optimization

####--------------------User Input ----------------------------- ###

with open("static_input\optimizer_input1.json", "r") as f:
    json_data = json.load(f)
###---------------------User Input Ends ------------------------- ###
#json object
run_optimization(json_data)

