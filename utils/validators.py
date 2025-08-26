import datetime
import numpy as np

def isNaN(num):
    return num != num

def convert_to_json_serializable(data):
    if isinstance(data, dict):
        return {convert_to_json_serializable(k): convert_to_json_serializable(v) for k, v in data.items()}
    elif isinstance(data, list):
        return [convert_to_json_serializable(item) for item in data]
    elif isinstance(data, datetime.datetime):  # Sử dụng datetime.datetime thay vì datetime
        return data.strftime('%Y-%m-%d %H:%M:%S')  # Chuyển đổi datetime thành chuỗi
    elif isinstance(data, (np.int64, np.int32, np.int16, np.int8)):
        return int(data)  # Chuyển đổi int64 thành int
    else:
        return data
    
def check_null(string_value):
    if string_value == None:
        return 'NULL'
    return "'"+str(string_value)+"'"