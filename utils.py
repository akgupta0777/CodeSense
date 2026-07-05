import json

def store_in_json(data,file_name):
    with open(file_name,"w",encoding="utf-8") as file:
        json.dump(data, file)
