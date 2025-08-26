from constants.http_status_code import *
from flask import Blueprint, app, request, jsonify, Response
from werkzeug.security import check_password_hash, generate_password_hash
from flask_jwt_extended import jwt_required, create_access_token, create_refresh_token, get_jwt_identity
from flasgger import swag_from
from database import *
from error_handle import *
import traceback
from collections import Counter
import ast
import pandas as pd
import cx_Oracle
from utils.database import *
from utils.validators import *
import requests
import openpyxl
from openpyxl.styles import Alignment
import io
from openpyxl.styles import Alignment, Border, Side, Font, PatternFill
from constants.permission_code import *
from controller.auth_middleware import *

tool_infors = Blueprint("tool_infors", __name__, url_prefix="/api/v1/tool_infors")

@tool_infors.get("/machine_histories/<string:machine>/<int:tool_holder>")
@swag_from("../docs/tool_infors/get_records.yaml")
def get_records(machine, tool_holder):
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        print("select top(1) * FROM [KnifeCNCSystem].[dbo].[CNCtool_history] where Machine = '" + machine +"' and ToolHolder = '" + str(tool_holder) + "' order by TimeReplace desc")
        cursor.execute("select top(1) * FROM [KnifeCNCSystem].[dbo].[CNCtool_history] where Machine = '" + machine +"' and ToolHolder = '" + str(tool_holder) + "' order by TimeReplace desc")
        all_records = cursor.fetchall()
    
        # If data from query is empty
        if is_query_result_empty(all_records):
            ret = {
                'status':False,
                'message':'Not exist data!'
            }
            return jsonify(ret), HTTP_400_BAD_REQUEST

        # Elif data from query is not empty
        ret = {
                'status':True,
                'message':'Get tool informations by machine and tool holder successfully!',
                'data':[]
            }
        
        for item in all_records:
            idx, msnv, worker_order, arbor_code, arbor_type, tool_type, machine, tool_holder, tool_value, quantity_of_toolheads, tool_limit, toollife_return, time_replace, time_return, status = item
            ret['data'].append({
                'msnv':msnv.strip(),
                'worker-order':worker_order,
                'arbor-code':arbor_code.strip(),
                'arbor-type':arbor_type.strip(),
                'tool-type':tool_type.strip(),
                'machine':machine,
                'tool-holder':tool_holder,
                'tool-value':tool_value,
                'quantity-of-toolheads': quantity_of_toolheads,
                'tool-limit':tool_limit,
                'toollife-return':toollife_return,
                'time-replace': time_replace.strftime("%Y-%m-%d %H:%M:%S"),
                'time-return': time_return,
                'status': status
            })

        return jsonify(ret), HTTP_200_OK
    except Exception as e:
        ret = {
            'status':False,
            'message': str(e)
        }
        Systemp_log(traceback.format_exc(), "get_records").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR   
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close() 

@tool_infors.get("/machine_histories/<string:machine>")
@swag_from("../docs/tool_infors/get_all_records.yaml")
def get_all_records_records(machine):
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute("select top(1) * FROM [KnifeCNCSystem].[dbo].[CNCtool_history] where Machine = '" + machine +"'")
        machine_records = cursor.fetchall()

        # If data from query is empty
        if is_query_result_empty(machine_records):
            ret = {
                'status':False,
                'message':'Not exist data!'
            }
            return jsonify(ret), HTTP_400_BAD_REQUEST
        
        # Elif data from query is not empty
        ret = {
                'status':True,
                'message':'Get ',
                'data':[]
            }
        
        for tool_holder_num in range(24):
            cursor.execute("select top(1) * FROM [KnifeCNCSystem].[dbo].[CNCtool_history] where Machine = '" + machine +"' and ToolHolder = '" + str(tool_holder_num) + "' order by TimeReplace desc")
            infor_records = cursor.fetchall()

            if is_query_result_empty(infor_records):
                # Nếu dữ liệu rỗng thì lấy None hết cho tất cả các giá trị  
                ret['data'].append({
                    'knife-order': tool_holder_num,
                    'msnv': None,
                    'worker-order': None,
                    'arbor-code': None,
                    'arbor-type': None,
                    'tool-type': None,
                    'machine': None,
                    'tool-holder': None,
                    'tool-value': None,
                    'quantity-of-toolheads': None,
                    'tool-limit': None,
                    'toollife-return': None,
                    'time-replace': None,
                    'time-return': None,
                    'status': None
                })
            else:
                # Lấy dữ liệu nếu dữ liệu không trống
                idx, msnv, worker_order, arbor_code, arbor_type, tool_type, machine, tool_holder, tool_value, quantity_of_toolheads, tool_limit, toollife_return, time_replace, time_return, status = infor_records[0]

                ret['data'].append({
                    'knife-order': tool_holder_num,
                    'msnv':msnv.strip(),
                    'worker-order':worker_order,
                    'arbor-code':arbor_code.strip(),
                    'arbor-type':arbor_type.strip(),
                    'tool-type':tool_type.strip(),
                    'machine':machine,
                    'tool-holder':tool_holder,
                    'tool-value':tool_value,
                    'quantity-of-toolheads': quantity_of_toolheads,
                    'tool-limit':tool_limit,
                    'toollife-return':toollife_return,
                    'time-replace': time_replace.strftime("%Y-%m-%d %H:%M:%S"),
                    'time-return': time_return,
                    'status': status
                })
        
        return jsonify(ret), HTTP_400_BAD_REQUEST
    except Exception as e:
        ret = {
            'status':False,
            'message': str(e)
        }
        Systemp_log(traceback.format_exc(), "get_all_records").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

def check_name(data_list, name, machine_or_knife_string):
    if len(data_list) ==  0:
        return -1
    
    for idx, item in enumerate(data_list):
        if item[machine_or_knife_string] == name:
            return idx
    
    return -1

@tool_infors.post("/machine_histories")
@swag_from("../docs/tool_infors/get_all_machine_history_records.yaml")
def get_all_machine_history_records():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        time_start = request.json['time-start']
        time_end = request.json['time-end']
        machines = request.json['machines']
        
        if len(machines) == 1:
            print("select * FROM [KnifeCNCSystem].[dbo].[CNCtool_history] where Machine = '"+machines[0]+"' and TimeReplace >= '"+time_start+"' and TimeReplace <= '"+time_end+"' order by Machine, TimeReplace desc")
            cursor.execute("select * FROM [KnifeCNCSystem].[dbo].[CNCtool_history] where Machine = '"+machines[0]+"' and TimeReplace >= '"+time_start+"' and TimeReplace <= '"+time_end+"' order by Machine, TimeReplace desc")
            all_machine_records = cursor.fetchall()
        else:
            print("select * FROM [KnifeCNCSystem].[dbo].[CNCtool_history] where Machine in "+str(tuple(machines))+" and TimeReplace >= '"+time_start+"' and TimeReplace <= '"+time_end+"' order by Machine, TimeReplace desc")
            cursor.execute("select * FROM [KnifeCNCSystem].[dbo].[CNCtool_history] where Machine in "+str(tuple(machines))+" and TimeReplace >= '"+time_start+"' and TimeReplace <= '"+time_end+"' order by Machine, TimeReplace desc")
            all_machine_records = cursor.fetchall()

        # If data from query is empty
        if is_query_result_empty(all_machine_records):
            ret = {
                'status':False,
                'message':'Not exist data!'
            }
            return jsonify(ret), HTTP_400_BAD_REQUEST
        
        # Elif data from query is not empty
        ret = {
                'status':True,
                'message':'Get machine histories succesfully!',
                'data':[] # [{'machine1': aaa, 'knives_data': [{}]}]
            }
        
        for item in all_machine_records:
            idx, msnv, worker_order, arbor_code, arbor_type, tool_type, machine, tool_holder, tool_value, quantity_of_toolheads, tool_limit, toollife_return, time_replace, time_return, status = item
            
            idx_machine = check_name(ret['data'], machine, 'machine')
            if idx_machine == -1:
                ret['data'].append({
                    'machine': machine,
                    'knives-data': []
                })

                # Khởi tạo danh sách 24 dao để chứa dữ liệu
                for temp_idx in range(24):
                    ret['data'][idx_machine]['knives-data'].append({
                        'knife-order': temp_idx + 1,
                        'history-data': []
                    })
            else:
                idx_knives = check_name(ret['data'][idx_machine]['knives-data'], tool_holder, 'knife-order')
                
                # Thêm dữ liệu vào knives_data
                ret['data'][idx_machine]['knives-data'][idx_knives]['history-data'].append({
                    'msnv':msnv.strip(),
                    'worker-order':worker_order,
                    'arbor-code':arbor_code.strip(),
                    'arbor-type':arbor_type.strip(),
                    'tool-type':tool_type.strip(),
                    'machine':machine,
                    'tool-holder':tool_holder,
                    'tool-value':tool_value,
                    'quantity-of-toolheads': quantity_of_toolheads,
                    'tool-limit':tool_limit,
                    'toollife-return':toollife_return,
                    'time-replace': time_replace.strftime("%Y-%m-%d %H:%M:%S"),
                    'time-return': time_return,
                    'status': status
                })

        for machine in machines:
            if check_name(ret['data'], machine, 'machine') == -1:
                save_dict = {
                    'machine': machine,
                    'knives-data': []
                }

                # Khởi tạo danh sách 24 dao để chứa dữ liệu
                for temp_idx in range(24):
                    save_dict['knives-data'].append({
                        'knife_order': temp_idx + 1,
                        'history-data': []
                    })
                
                ret['data'].append(save_dict)
    
        return jsonify(ret), HTTP_200_OK
    except Exception as e:
        ret = {
            'status':False,
            'message': str(e)
        }
        Systemp_log(traceback.format_exc(), "get_all_machine_history_records").append_new_line()
        return jsonify(ret),500
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

# --------------

@tool_infors.get("/<string:machine>")
@swag_from("../docs/tool_infors/get_tool_infors.yaml")
@token_required_and_permissions
def get_tool_infors(role, permissions, machine):
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        # Check xem có phải Manager không?
        if role < 100:
            ret = {
                'status':False,
                'message':'Sorry, permission denied!'
            }
            return jsonify(ret), HTTP_403_FORBIDDEN
        
        # Check xem có permission không?
        id_permission = CNC_SPECIFICATIONS_STATUS_VIEW
        binary_number = bin(int(permissions, 16))[2:]

        cursor.execute("select count(*) from [KnifeCNCSystem].[dbo].[Permission_Name]")
        num_permissions = cursor.fetchone()

        binary_number = binary_number.zfill(num_permissions[0])
        permission_value = binary_number[-id_permission]

        if not int(permission_value):
            ret = {
                'status':False,
                'message':'Sorry, your role does not have this permission!'
            }
            return jsonify(ret), HTTP_403_FORBIDDEN

        cursor.execute("select * from Arbor where Status = 'installed' and Machine ='"+ machine +"'")
        arbor_infors = cursor.fetchall()
        
        if is_query_result_empty(arbor_infors):
            ret = {
                'status':False,
                'message':'Not exist data!'
            }
            return jsonify(ret), HTTP_400_BAD_REQUEST
        
        ret = {
                'status':True,
                'message':'Get tool information from machine successfully!',
                'data':{
                    'tool-infors': []
                }
            }

        for item in arbor_infors:
            id, arbor_code, arbor_type, tool_type, quantity_of_toolheads, tool_limit, tool_life, machine, tool_holder, length, l_repair, d_repair, status, work_order, product_name = item
            ret['data']['tool-infors'].append({
                'arbor-code': arbor_code,
                'arbor-type': arbor_type,
                'tool-type': tool_type,
                'quantity-of-toolheads': quantity_of_toolheads,
                'tool-holder': tool_holder,
                'tool-life': tool_life,
                'machine': machine,
                'tool-limit': tool_limit,
                'length': length,
                'l-repair': l_repair,
                'd-repair': d_repair,
                'status': status,
                'work-order': work_order,
                'product-name': product_name
            })

        tool_holder_list = [idx + 1 for idx in range (24)]
        tool_holder_now = [item['tool-holder'] for item in ret['data']['tool-infors']]

        list_empty_holder = list(set(tool_holder_list) - set(tool_holder_now))

        if len(list_empty_holder) > 0:
            for tool_holder_idx in list_empty_holder:
                ret['data']['tool-infors'].append({
                    'arbor-code': None,
                    'arbor-type': None,
                    'tool-type': None,
                    'quantity-of-toolheads': None,
                    'tool-holder': tool_holder_idx,
                    'tool-life': None,
                    'machine': None,
                    'tool-limit': None,
                    'length': None,
                    'l-repair': None,
                    'd-repair': None,
                    'status': None,
                    'work-order': None,
                    'product-name': None
                })

        ret['data']['tool-infors'].sort(key=lambda item:item['tool-holder'], reverse=False)

        return jsonify(ret), HTTP_200_OK
    except Exception as e:
        ret = {
            'status':False,
            'message': str(e)
        }
        Systemp_log(traceback.format_exc(), "get_tool_infors").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()
    
@tool_infors.post("/work_orders")
@swag_from("../docs/tool_infors/all_work_orders.yaml")
def get_all_worker_orders():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        time_start = request.json['time-start']
        time_end = request.json['time-end']
        
        print("select Workorder, Productname, ReleasedQTY, Time_Start, Time_Close from [KnifeCNCSystem].[dbo].[Work_order] where Time_Start >= '"+time_start+"' and Time_Close <= '"+time_end+"'")
        cursor.execute("select Workorder, Productname, ReleasedQTY, Time_Start, Time_Close from [KnifeCNCSystem].[dbo].[Work_order] where Time_Start >= '"+time_start+"' and Time_Close <= '"+time_end+"'")
        all_work_orders = cursor.fetchall()

        # If data from query is empty
        if is_query_result_empty(all_work_orders):
            ret = {
                'status':False,
                'message':'Not exist data!'
            }
            return jsonify(ret), HTTP_400_BAD_REQUEST
        
        # Elif data from query is not empty
        ret = {
                'status':True,
                'message':'Get all workorders successfully!',
                'data':[]
            }
        
        for item in all_work_orders:
            work_order, product_name, release_quantity, time_start_temp, time_close_temp = item
            
            # Get machine list
            machine_list = []

            cursor.execute("select distinct(Machine) from Arbor where Workorder = '"+work_order+"'")
            workorder_infors = cursor.fetchall()

            if len(workorder_infors) > 0:
                for item in workorder_infors:
                    machine = item[0]
                    if len(machine) > 0:
                        machine_list.append(machine)

            # Thêm dữ liệu vào work
            ret['data'].append({
                'work-order':work_order.strip(),
                'product-name':product_name,
                'release-quantity':release_quantity,
                'time-start':time_start_temp.strftime("%Y-%m-%d %H:%M:%S"),
                'time-close':time_close_temp.strftime("%Y-%m-%d %H:%M:%S"),
                'machines': machine_list
            })
        
        return jsonify(ret), HTTP_200_OK
    except Exception as e:
        ret = {
            'status':False,
            'message': str(e)
        }
        Systemp_log(traceback.format_exc(), "get_all_work_orders").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()
    
@tool_infors.post("/work_orders_temp")
@swag_from("../docs/tool_infors/all_work_orders_temp.yaml")
@token_required_and_permissions
def get_all_worker_orders_temp(role, permissions):
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        # Check xem có phải Manager không?
        if role < 100:
            ret = {
                'status':False,
                'message':'Sorry, permission denied!'
            }
            return jsonify(ret), HTTP_403_FORBIDDEN
        
        # Check xem có permission không?
        id_permission = CNC_SPECIFICATIONS_REPLENISHMENT_VIEW
        binary_number = bin(int(permissions, 16))[2:]

        cursor.execute("select count(*) from [KnifeCNCSystem].[dbo].[Permission_Name]")
        num_permissions = cursor.fetchone()

        binary_number = binary_number.zfill(num_permissions[0])
        permission_value = binary_number[-id_permission]

        if not int(permission_value):
            ret = {
                'status':False,
                'message':'Sorry, your role does not have this permission!'
            }
            return jsonify(ret), HTTP_403_FORBIDDEN
        
        time_start = request.json['time-start']
        time_end = request.json['time-end']
        
        print("select * from [KnifeCNCSystem].[dbo].[CNCtool_history] where TimeReplace >= '"+time_start+"' and TimeReplace <= '"+time_end+"'")
        cursor.execute("select * from [KnifeCNCSystem].[dbo].[CNCtool_history] where TimeReplace >= '"+time_start+"' and TimeReplace <= '"+time_end+"'")
        all_work_orders = cursor.fetchall()

        # If data from query is empty
        if is_query_result_empty(all_work_orders):
            ret = {
                'status':False,
                'message':'Not exist data!'
            }
            return jsonify(ret), HTTP_400_BAD_REQUEST
        
        # Elif data from query is not empty
        ret = {
                'status':True,
                'message':'Get all workorders successfully!',
                'data':[]
            }
        
        for item in all_work_orders:
            id, msnv, work_order, arbor_code, arbor_type, tool_type, machine_temp, tool_holder, tool_value, quantity_of_toolheads, tool_limit, toollife_return, time_replace, time_return, status = item

            # Thêm dữ liệu vào work
            try:
                ret['data'].append({
                    'msnv': msnv,
                    'work-order':work_order.strip(),
                    'arbor-code':arbor_code,
                    'arbor-type':arbor_type,
                    'tool-type':tool_type,
                    'machine': machine_temp,
                    'tool-holder':tool_holder,
                    'tool-value':round(tool_value,3),
                    'quantity-of-toolheads': quantity_of_toolheads,
                    'tool-limit':tool_limit,
                    'toollife-return':toollife_return,
                    'time-start':time_replace.strftime("%Y-%m-%d %H:%M:%S"),
                    'time-close':time_return.strftime("%Y-%m-%d %H:%M:%S"),
                    'status': status
                })
            except:
                ret['data'].append({
                    'msnv': msnv,
                    'work-order':work_order.strip(),
                    'arbor-code':arbor_code,
                    'arbor-type':arbor_type,
                    'tool-type':tool_type,
                    'machine': machine_temp,
                    'tool-holder':tool_holder,
                    'tool-value':round(tool_value,3),
                    'quantity-of-toolheads': quantity_of_toolheads,
                    'tool-limit':tool_limit,
                    'toollife-return':toollife_return,
                    'time-start':time_replace.strftime("%Y-%m-%d %H:%M:%S"),
                    'time-close':time_return,
                    'status': status
                })

            ret['data'].sort(key=lambda item:item['time-start'], reverse=True)
        
        return jsonify(ret), HTTP_200_OK
    except Exception as e:
        ret = {
            'status':False,
            'message': str(e)
        }
        Systemp_log(traceback.format_exc(), "all_work_orders_temp").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()
    
@tool_infors.post('/zoler') 
@swag_from('../docs/tool_infors/zoler_data.yaml')
@token_required_and_permissions
def get_zoler_data(role, permissions):
    try:
        # Tạo cusor để kết nối với database
        conn = get_db_connection()
        cursor = conn.cursor()

        # Check xem có phải Manager không?
        if role < 100:
            ret = {
                'status':False,
                'message':'Sorry, permission denied!'
            }
            return jsonify(ret), HTTP_403_FORBIDDEN
        
        # Check xem có permission không?
        id_permission = ZOLLER_HISTORY_VIEW
        binary_number = bin(int(permissions, 16))[2:]

        cursor.execute("select count(*) from [KnifeCNCSystem].[dbo].[Permission_Name]")
        num_permissions = cursor.fetchone()

        binary_number = binary_number.zfill(num_permissions[0])
        permission_value = binary_number[-id_permission]

        if not int(permission_value):
            ret = {
                'status':False,
                'message':'Sorry, your role does not have this permission!'
            }
            return jsonify(ret), HTTP_403_FORBIDDEN

        datetime_start = request.json['datetime-start']
        datetime_end = request.json['datetime-end']

        cursor.execute("select * from [KnifeCNCSystem].[dbo].[Tool] where Time_measure >= '"+datetime_start+"' and Time_measure <= '"+datetime_end+"' order by Time_measure desc")
        zoler_list = cursor.fetchall()

        # If data from query is empty
        if zoler_list == None:
            ret = {
                'status':False,
                'message':'Not exist data!'
            }
            return jsonify(ret), HTTP_400_BAD_REQUEST

        # Elif data from query is not empty
        ret = {
                'status':True,
                'message':'Get zoler data successfully!',
                'data':[]
            }
        
        if len(zoler_list) == 0:
            ret['data'] = None                  
            return jsonify(ret), HTTP_200_OK
    

        for item in zoler_list:
            id, msnv, work_order, arbor_code, arbor_type, tool_type, machine, tool_holder, tool_value, status, time_measure = item
            if time_measure is not None:
                time_measure = time_measure.strftime("%Y-%m-%d %H:%m:%S")
            ret["data"].append({
                'id': id,
                'msnv': msnv,
                'work-order': work_order,
                'arbor-code': arbor_code,
                'arbor-type': arbor_type,
                'tool-type': tool_type,
                'machine': machine,
                'tool-holder': tool_holder,
                'tool-value': tool_value,
                'status': status,
                'time-measure': time_measure
            })
        
        return jsonify(ret), HTTP_200_OK
    except Exception as e:
        ret = {
            'status':False,
            'message': str(e)
        }
        Systemp_log(traceback.format_exc(), "zoler_data").append_new_line()
        return jsonify(ret),500
    
def get_unitprice_by_tooltype():
    # Replace 'your_username', 'your_password', 'your_host:port/service' with your actual database information
    dsn_tns = cx_Oracle.makedsn('192.168.0.211', '1521', service_name='topprod')
    connection = cx_Oracle.connect(user='app', password='app#22979313', dsn=dsn_tns)

    # Create a cursor
    cursor = connection.cursor()

    # Example SELECT query
    query = "SELECT TRIM(IMB01), SUM(TRIM(CASE WHEN IMB218 = 0 THEN IMB118 ELSE IMB218 END )), SUM(TRIM(IMG10)) FROM vc.IMB_FILE IMB LEFT JOIN vc.IMG_FILE IMG ON IMB.IMB01 = IMG.IMG01 WHERE (IMB01 like 'FGB%' OR IMB01 ='FGDB04-VBMT110304HQ') GROUP BY IMB01"
    cursor.execute(query)

    my_dict = {}

    # Fetch and print results
    for row in cursor.fetchall():
        my_dict[row[0]] = row[1]
    
    # Close the cursor and connection
    cursor.close()
    connection.close()

    return my_dict

def get_knife_workorder_details(work_order_code):
    url = f'http://192.168.8.127:5000/api/v1/work_order/knife_workorder_details/work_order={work_order_code}'

    try:
        Req = requests.get(url)
        Req.raise_for_status()  # Kiểm tra lỗi HTTP status code
        return Req.json()
    except requests.exceptions.RequestException as e:
        print(f"An error occurred: {e}")

'''
- API lấy dữ liệu cho báo cáo lượng dùng vật liệu của một mã vật liệu (Ví dụ VẬT LIỆU-1811036)
+ Input: datetime_start, datetime_end
+ Output:
'''
@tool_infors.post("/tooltype_details_by_dmcproduct")
@swag_from("../docs/tool_infors/get_tooltype_details_by_dmcproduct_daybyday.yaml")
def get_tooltype_details_by_dmcproduct_daybyday(role, permissions):
    try:
        conn = pyodbc.connect('Driver={SQL Server}; Server=192.168.8.127; uid=sa; pwd=1234;Database=KnifeCNCSystem; Trusted_Connection=No;',timeout=1)
        cursor = conn.cursor()
        
        unit_prices_by_tooltype = {'FGBDA2-TPGH-090204L': 17.938, 'FGBDA2-TBGT-060102L': 11.909808, 'FGBDA2-VNMG-16040N': 22.69484, 'FGBD01-4EN-G105-104F': 152.499656, 'FGBD01-2EN-6-60': 28.276, 'FGBA03-7': 8.655675, 'FGBB01-PT3/8-19': 110.53926, 'FGBDA2-APKT-1003PDTR': 14.2668, 'FGBDA2-ADNT-160308SR': 14.262, 'FGBB01-M91X190-4.0': 1882.5, 'FGBA02-11': 2.092, 'FGBD01-2EN-G105-103': 166.487428, 'FGBA03-13.2': 24.71, 'FGBA03-11': 15.1, 'FGBA03-11.3': 22.56432, 'FGBDA2-VNMG-160404PM': 7.916574, 'FGBDA2-SCMT-09T308N': 13.69125, 'FGBDA2-HNPJ-0905ANSN': 24.8914, 'FGBD01-6EN-20312110': 63.307332, 'FGBD01-5EN-222012110': 328.55, 'FGBD06-R0.5X12X50L': 13.11474, 'FGBB03-M12X1.75': 1.759788, 'FGBB03-M16X2.0': 1.28088, 'FGBA11-8': 1.864108, 'FGBDA2-WNMG-080408N': 9.482308, 'FGBD04-GMM2020': 28.88157, 'FGBD01-4EN-D2045100L': 144.393334, 'FGBD04-DCMT-070204': 11.078144, 'FGBJ10-BT40-C32-105': 131.001266, 'FGBJ10-BT40XSPU13100': 63.14423, 'FGBJ51-ER32-10': 10.32875, 'FGBJ50-THR32-40': 812000, 'FGBA03-4.1': 3.927, 'FGBA03-6.5': 6.885, 'FGBJ15-Z-MLP34L': 1.357467, 'FGBJ15-Z-MC622': 2.714934, 'FGBDA3-16IR2.0ISO': 28.946664, 'FGBDA2-TPGH-110304L': 40.86969, 'FGBJA1-S25R-SCLPR09': 35.771452, 'FGBD04-MGMN300PC9030': 23.291856, 'FGBD01-4EN-D41250L': 7.039152, 'FGBJ51-A-9MM': 30.95132, 'FGBD01-4EN-D618650L': 218.179054, 'FGBB01-M2.5X0.45': 17.26, 'FGBJA3-SER-2525M16': 42.562533, 'FGBB09-M14X1.5': 90.0148, 'FGBA03-14.7': 141.36, 'FGBC01-1/2X3/4': 108.14, 'FGBE07-D6605233.42.5': 23.603544, 'FGBJA1-SCLCL06-10': 25.026635, 'FGBJA1-SCLCL06-12': 25.594515, 'FGBJA1-C12Q-STUPR11': 99.285478, 'FGBD01-4EN-D6X100': 32.872, 'FGBD04-HFPR3003IC354': 67.607046, 'FGBD04-GER-250-020E': 35.149851, 'FGBJA1-C07K-SCLCR04': 124.22368, 'FGBD04-CCMT060208': 13.176458, 'FGBD04-CCGT0401003R': 16.71684, 'FGBZ02LD-BT30A': 52.225, 'FGBA03-6.5X45LX9X90L': 61.073685, 'FGBD04-DNMG150404PQ': 9.352, 'FGBJA1-S40T-PDQNR15': 163.48, 'FGBD01-4EN-D6.52575L': 102.107781, 'FGBB01-M2X0.4': 11.1111, 'FGBD04-XSNM250710.55': 66.506934, 'FGBJA1-WEX2022E': 75.41, 'FGBJA1-C05H-SCLCR03': 130.47334, 'FGBJA3-SVQCR-2525M16': 33.248471, 'FGBJ15-Z-BT30-45': 4.7575, 'FGBD01-2EN-14.54095L': 63, 'FGBD04-TNGG160402L-S': 23.9055, 'FGBD04-TNGG160404R-S': 7.81949, 'FGBJA1-S16Q-SDUCR11': 64.95, 'FGBD01-2EN-G102-115X': 42.850805, 'FGBA03-19': 28.753382, 'FGBJ51-ER25-10': 10.952, 'FGBJ51-ER40-15': 10.098313, 'FGBA02-9': 0.66726, 'FGBA03-10.9CO': 10.437902, 'FGBJ51-ER40-9': 10.098313, 'FGBJ51-ER16-2': 10.466666, 'FGBJA1-S25Q-SVQBR11': 50.446477, 'FGBD01-4EN-D5.215100L': 97.854, 'FGBJ51-BT40XFMA25.4': 35.758099, 'FGBD01-2EN-D635100L': 14.430262, 'FGBD07-4ENR14D1050L': 10.969725, 'FGBA03-9.1': 9.6274, 'FGBZ02ETHR2540': 84.137712, 'FGBJ15-Z-TN16-3': 9.753334, 'FGBJ15-Z-LT-3': 6.578, 'FGBJ10-BT50A25.4-90': 72.802093, 'FGBJ15-Z-LCS513': 4.324, 'FGBJ15-Z-CS25': 0.838333, 'FGBE07-2016601958T': 40.404008, 'FGBJ15-Z-MVN-32': 6.186925, 'FGBJ50-4X5': 37.13412, 'FGBD01-4EN-1540100': 551.082216, 'FGBD04-TNMA160404': 8.025, 'FGBJA3-ETJNR-2525M': 40.522164, 'FGBJ51-ER32-19': 8.268, 'FGBJ51-ER40-19': 8.744, 'FGBA03-10.3': 24.256, 'FGBJ15W-ISO-50': 10.27, 'FGBZ02LD-BT40A': 215.96, 'FGBDA4-16IRG60-BMS': 6.6635, 'FGBJA3-SVJCR2525K16': 92.14569, 'FGBDA2-QOMT1342R-M2': 5.484863, 'FGBJA3-MTJNL3232P-16': 65.81835, 'FGBJ15-Z-LW-4B': 3.469824, 'FGBJ15-Z-LSC-513': 4.81034, 'FGBJ10-BT50XBST-100': 151.382205, 'FGBJ10-BT40XBST-70': 122.86092, 'FGBDA2-TPGT080204L-W': 12.765861, 'FGBJ15-Z-CS35': 1.236, 'FGBJ11-P26339R25': 103.5542, 'FGBD01-6EN-401020130': 19.425189, 'FGBD04-TNMG110204': 3.562967, 'FGBA03-35': 82.601004, 'FGBA03-8.8': 
        47.196, 'FGBJ10-BT40XSBL6-70': 83.134, 'FGBD04-VNMG160404MU': 25.88145, 'FGBE07-D12.7D14.5': 96.094791, 'FGBJ09-D47X23XR3': 866.768117, 'FGBJ12-SEB09N-TP08': 47.652485, 'FGBDA2-SCMT-060205': 18.179176, 'FGBJ12-HNBJ16': 167.38, 'FGBJ12-EB10.5A': 49.56891, 'FGBD01-4EN-28.31660': 170.988515, 'FGBJ51-BT50XER40-80': 110.8, 'FGBD01-4EN-D38650L': 22.324, 'FGBA03-3.6': 1.114538, 'FGBJ11-MEW16S16102T': 139.32, 'FGBD01-2EN-41050': 9.186093, 'FGBD01-4EN-D14.15251': 252.186, 'FGBD01-4EN-D11.65251': 125.314, 'FGBD01-4EN-6.123570L': 49.62, 'FGBD01-4EN-31550L': 9.7275, 'FGBD01-2EN-61875': 25.962, 'FGBD01-4EN-4DX50L': 9.714, 'FGBD01-4EN-1R3D50L': 9.9915, 'FGBD01-4EN-42060L': 15.253, 'FGBJ15-Z-CP50-24': 2.839, 'FGBD04-VNMG160408ER': 8.767334, 'FGBJ15-Z-DAT40-A': 10.0215, 'FGBJ10-BT50XFMB27-90': 75.693333, 'FGBJA3-ETJNL-2020K16': 43.5, 'FGBD04-MGMN500M': 9.194, 'FGBJ11-EAX2020EL150': 71.615, 'FGBJ51-SLC12-03': 25.33, 'FGBJ51-SKS16-07': 6.4375, 'FGBJ12-C5390B5850040': 312.084, 'FGBA03-10X120': 42, 'FGBJ51-ER160H-04': 29.26, 'FGBJ12-R429UA12EDC83': 197.89, 'FGBA03-11.8X55X102': 759.81768, 'FGBD04-CCMT09T304HQ': 11.17362, 'FGBE07-9': 90.09, 'FGBB09-M20X2.5': 61.36, 'FGBD01-4EN-1.5R6C50L': 26.286, 'FGBD01-4EN-1R4C50L': 37.532, 'FGBD01-4EN-2R8C50L': 23.892, 'FGBJ51-ER160H-06': 29.26, 'FGBD04-DNMG150408MS': 15.164721, 'FGBE10-16D-75L': 198.04788, 'FGBD01-4EN-3.83X16X50': 108.2486, 'FGBJA3-EWN2-32CK5': 428.6625, 'FGBJ12-EB16N': 44.55, 'FGBB09-M8X1.25-OH5': 66.8958, 'FGBJ12-BJ1616-068': 32.397, 'FGBJ11-D25X116': 260.86, 'FGBA03-10.1': 69.087336, 'FGBD01-4EN-D3X60L': 15.536, 'FGBD01-4EN-670120': 63.08588, 'FGBE10-1823.7D-100L': 186.969498, 'FGBJ10-BT40XER40-120': 41.046, 'FGBA03-5.8X28X66': 102.474852, 'FGBD01-4EN-D627100L': 92.653515, 'FGBA05-10X90': 16.916, 'FGBJ11-TTER2525-6': 256.995, 'FGBD01-4EN-D101075L': 105.996, 'FGBJ15-KTFSS08800': 118.3, 'FGBD01-4EN-6.920100': 75.107388, 'FGBD01-4EN-720100': 52.804, 'FGBB01-M3X0.5': 11.97, 'FGBJ51-BT50CBI6BJ16': 182.18, 'FGBJ15-Z-BFTZ0306IP': 6.4476, 'FGBD01-5EN-18814200': 35.94, 'FGBD01-4EN-D52050L': 34.79611, 'FGBDA2-WNMX-130404FM': 21.044895, 'FGBE-12.5KG': 15.947, 'FGBD01-2EN-1R22050': 12.954, 'FGBA03-3.8X66': 30.104, 'FGBA03-5.8X66': 38.9, 'FGBA03-6.8X79': 59.472, 'FGBJ09-A40TSTFCR/L16': 245.95, 'FGBD01-4EN-0R4D50L': 26.208, 'FGBD01-4EN-D1218.883': 123.32, 'FGBD01-4EN-0.5R2550': 21.982, 'FGBB01-M4X0.7-Z-PRO': 52.32429, 'FGBJ15-Z-SMT-322': 6.275, 'FGBA03-6.8X65X92': 215.55, 'FGBHB501-D5AP15L80': 451.704, 'FGBHB550-SCD121-0750': 171.286785, 'FGBJ09-TTER2525-6': 181.426666, 'FGBJA9-DW300-B40-72': 444.913334, 'FGBJ51-BT40XER25-120': 33.37, 'FGBB09-SP-OX-M8X1.25': 7.96, 'FGBJ51-BT50XER16-135': 84.618571, 'FGBJ51-BT50XER20-135': 84.618, 'FGBJ09-S40T-MVUNRL16': 136.305, 'FGBJ51-ER40-8': 8.744, 'FGBJ51-BT40XER16A-16': 34.975, 'FGBJ10-A40T-MWLNR08': 159.02, 'FGBJ51-BT40XER32-120': 40, 'FGBJ51-BT40XER25-150': 34.98, 'FGBJ51-BT40XER32-150': 80.61, 'FGBD01-2EL-0.25R0.5C': 12.183, 'FGBJ10-NT40-FMB22': 34.68, 'FGBD01-2EN1R0.5X50LY': 11.112, 
        'FGBH69-2TX32DX150L': 257.89, 'FGBE11-D6XCHXL60XHA8': 422.7775, 'FGBD04-MP-CK-PR1225': 14.992, 'FGBJ11-BT50XER32-80': 100.98, 'FGBD04-N9GX04T002': 22.817556, 'FGBD01-2EN-025R650LY': 9.78, 'FGBJ10-S40T-MTUNR16A': 218.175, 'FGBA03-8.8X61XL98': 12.152727, 'FGBD01-4EN-D106-R': 32.0343, 'FGBA01-M5X0.8': 25.368272, 'FGBJ11-BT50XLC12-170': 149.26, 'FGBD01-4EN-D080-R': 29.282022, 'FGBJ51-NBC13-6AA': 87.98, 'FGBHB102-D24.8AP23': 2583.700149, 'FGBHB201-PCD-D7.1H7': 2163.470108, 'FGBHA301-M4X0.7': 41.264, 'FGBJ10-C5-RF123H25CE': 597.3, 'FGBD01-D6X50X120X4F': 117.152244, 'FGBD01-6EN-T20R0.5X6': 156.126066, 'FGBJ10-SHB16-4': 82.32, 'FGBJ51-BT50ADS20-125': 100.07, 'FGBJ51-448OD-16.5': 110.76, 'FGBDA2-D3X1X50L': 6.326, 'FGBDA2-D6X1X50L': 9.02, 'FGBD01-4EN-3R1X50LY': 6.027, 'FGBD01-4EN-4R1D60LY': 5.556, 'FGBD01-2EN-61875Y': 7.216, 'FGBJ51-C25-12': 30.396667, 'FGBJA3-A8XSTLPR910AE': 103.17, 'FGBJA3-WTKNL2020K16N': 41.94, 'FGBJ10-C07K-08AN': 126.82, 'FGBB01-M6X1.0-SPL': 618, 'FGBB09-M18X2.5': 42.995, 'FGBB09-M6X1.0X100': 15.235, 'FGBD01-4EN-19.9XR2': 598.311129, 'FGBD01-4EN-D3.83X120': 117.35508, 'FGBD04-25X150LX3T': 112.445602, 'FGBJ10-R220.48-0125': 1676.46, 'FGBJA1-S40S-SDUCR11': 215.606666, 'FGBD01-6EN-ATT035': 45.770001, 'FGBD01-4EN-EL20-4.0': 31.794, 'FGBJ12-BT40XMCK2-115': 80.64, 'FGBJ51-SLC20-20': 25.11, 'FGBB09-M4XISO2/6H': 62.169, 'FGBJ11-3TS2580-8.0': 605.7, 'FGBD04-C5570-2C': 916.2, 'FGBJ11-3TS2560-8.0': 500.18, 'FGBJ11-BT40SHR8-90': 214.992, 'FGBJ10-14D-F45XNH': 625.366666, 'FGBD01-4EN-10X10X61': 121.044, 'FGBD01-4EN-4.05X0.2R': 101.119239, 'FGBD01-4EN-12XR0.2': 133.4373, 'FGBB16-M4X0.7': 24.541536, 'FGBJ10-3EXA20XR0.5AC': 63.771, 'FGBD01-2EN-0.5R0.25': 12.699, 'FGBD01-2EN-3R1.5X50L': 6.027, 'FGBD01-4EN-D12X60': 106.92, 'FGBD01-2EN-2R150LH88': 4.121, 'FGBD04-CNMG120404HQ': 15.144, 'FGBD01-4EN-8X0.5R': 92.113334, 'FGBJ10-BT30-ER20A135': 39.083333, 'FGBD01-4EN-9.5X22X10': 163.509999, 'FGBJ51-SLC20-9-10': 25.375, 'FGBDA2-CCGT030101ML': 24.307242, 'FGBJA1-C06JSTUBR0607': 86.38, 'FGBD01-4EN-12XR1X95': 164.03505, 'FGBJ51-BT40FMB27-60': 45.83, 'FGBJ11-BT40XFMB32-60': 45.83, 'FGBE01-6X0.5RX75L': 27.22, 'FGBD01-4EN-11H45X100': 116.67, 'FGBD04-WDXT042004M': 14.9325, 'FGBA01-9.2X61X10': 164.0916, 'FGBJ10-BT40HSC12-090': 259, 'FGBJ10-BT40HSC08-090': 266, 'FGBJ10-BT40FMB2290IL': 140, 'FGBA03-12.1X300': 24.17, 'FGBA03-11.7': 6.64, 'FGBA03-11.6': 6.64, 'FGBA03-25': 44.3, 'FGBJA3-ECDGL-20-3M': 61.58, 'FGBJA3-EVJNR-2020K16': 43.505, 'FGBD04-OFEX05T305TN': 21.415952, 'FGBD01-4EN-8X50X110': 93.4, 'FGBJ51-BT30XER16-50': 31.3525, 'FGBD06-R0.4XD20X110L': 899.19405, 'FGBJ10-4TTE90312': 155.1575, 'FGBB09-M12X1.75-100L': 35.32, 'FGBJ09-SVJCR08': 60.41, 'FGBB09-M8X1.25-T': 19.36, 'FGBD01-2EN-6R3X100L': 21.457, 'FGBD01-4EN-4X75L': 16.556, 'FGBD01-4EN-6R1X90': 31.26, 'FGBJ09-MRX40-S32-12': 335.1, 'FGBA01-MKB4-22CL': 12.82, 'FGBD01-3EN-D10X120': 30.753333, 'FGBA03-3.7-HGS5-R': 17.928, 'FGBD01-2EN-G105-8.6R': 18.7444, 'FGBA03-11.6X71X118R': 29.216736, 'FGBD01-4EN-12X75-R': 29.030244, 'FGBD01-4EN-G104130R': 30.566, 'FGBD01-4EN-1540100R': 39.43924, 'FGBD01-4EN-D2075150R': 26.56, 'FGBD01-4EN-20R3.2150R': 92.960001, 'FGBJ51-ER25-D16': 8.21, 'FGBD01-4EN-D10R1X100': 40.398, 'FGBD04-19X95X168': 219.97, 'FGBD06-12X24XH8XL120': 22.887, 'FGBB16-M6X1-D8': 107.867601, 'FGBH70-2TX25DX75L': 641.666667, 'FGBB16-M6X1-TTS': 28.156666, 'FGBJ10-HSK-ASC32L115': 726.06, 'FGBJ10-HSK-ER16L100': 477.17, 'FGBJ51-ADS12-08MM': 57.166666, 'FGBJ10-HSK100AM24': 51.333794, 'FGBD01-4EN-D10X100L': 41.974, 'FGBD01-4EN-5.5X6X75': 65.993334, 'FGBD01-4EN-D4X75L': 12.852, 'FGBD01-4EN-D62060L-R': 30.4, 'FGBJ10-SDJCR2020K11': 120.706667, 'FGBA03-7X160': 7.23, 'FGBA03-5.55X6X44': 114.8936, 'FGBJ10-HSK-MLD32X120': 325.177273, 'FGBJ51-ASD08-08': 26.265, 'FGBDA2-VNMG160404-KC': 26.832, 'FGBD04-D86.5X4.5XD90': 292.41, 'FGBJ10-HSK-MLD32X100': 409.330909, 'FGBD01-4EN-12X75-H99': 45.12, 'FGBD01-4EN-D12X75L': 29.934, 'FGBD01-2EN-1R2450L': 5.899231, 'FGBD01-2EN-2R4450L': 6.229, 'FGBJ10-25X30X20': 219.36, 'FGBE04-22X30X5': 1.507, 'FGBJ10-BBT40MEGA20N': 271.14, 'FGBD04-MFH21S2003': 111.8, 'FGBJ10-MFWN90080R': 129.38, 'FGBD04-32X3TX160L': 282.16, 'FGBJ51-BT40-ADS12200': 115.368, 'FGBD01-4EN-16X40X100': 116.228888, 'FGBDA2-LNGX120516SR': 35.788512, 'FGBJ15-Z-M6X1.0P-10L': 2.603, 'FGBD01-4EN-5X90X50': 56.672456, 'FGBJ10-BT40X32X85': 108.18, 'FGBE14-3.175X10XHD': 6.774, 'FGBJ51-OZ25-20HD': 4.235, 'FGBD01-4EN-1R102575L': 26.248, 'FGBD06-R13D450L': 2.572, 'FGBD06-68-R0.51D450L': 11.536, 'FGBD07-68-D8R12575L': 49.204, 'FGBHB550-SCD121-750R': 48.6, 'FGBJ10-BT40-FMB22': 94.5, 'FGBD01-D1040100L4F': 17.9, 'FGBD04-MGMN500M-PC': 7.51, 'FGBD04-6R40-C32': 85.435, 'FGBJ15-Z-HI1814-HD': 1.22, 'FGBD04-CCMT09T304M3': 22.9386, 'FGBJ51-ER25-6MM': 11.85, 'FGBJ51-ER25-8MM': 11.86, 'FGBD01-8X30X5X70': 73.951564, 'FGBE04-P-SC100N-R1.1': 31.788, 'FGBD01-4EN-11.6X37R': 37.255, 'FGBD01-2EN-1R475L': 7.947, 'FGBD01-D2060D20150L': 144.02, 'FGBA03-5.1X6X44X82': 112.866591, 'FGBA01-5.55X6': 45.66, 'FGBB09-M6X1.0X6H': 34.2284, 'FGBD04-QI-NG-0300': 53.505, 'FGBD01-68-D1.5X5': 5.7475, 'FGBD07-68-D3R1X8': 15.21934, 'FGBD01-D6X25XD6X75L': 13.626, 'FGBF01-GBM 10RE': 48.67, 'FGBA01-3.445X66L': 162.400926, 'FGBD04-S16Q-STFCR11': 10.45, 'FGBA02-08': 1.38, 'FGBA01-D3.45X20XD4': 62.557816, 'FGBDA2-SNMG120408': 7.533738, 'FGBJ51-SDC12-10-HD': 13.88, 'FGBJ15-Z-170.3-852': 8.774, 'FGBJ10-BT40XSFCT6': 112.712143, 'FGBB01-T34B-PH01B03': 112.82559, 'FGBE14-3.175X0.3-HD': 6.866, 'FGBE14-3.175X0.5-HD': 13.03, 'FGBD01-D8R120D8': 16.31, 'FGBDA1-D20.66XD38': 360, 'FGBD04-J01-25-25': 275.26, 'FGBDA1-J01-R00.5-0': 1002.72, 'FGBE01-D090R0.5L075R': 9.430842, 'FGBJ10-BT40TE10120L': 144.62, 'FGBJ10-BT40SFCT10-90': 104.855, 'FGBDA1-NMGT8430': 12.072506, 'FGBE01-16R5.5-R': 33.65481, 'FGBDA1-LOGU030316GM': 14.23, 'FGBDA1-OEHT0604AEER': 22.62798, 'FGBE01-16X16D4T100L': 82.3968, 'FGBD04-D38.8X31.5XC1': 199.571818, 'FGBD04-C3SVHBL': 288.01, 'FGBA03- 8.8X71X128X10': 257.2207, 'FGBB09-E60M4TXC-JIS': 26.680156, 'FGBJ15-Z-TSC44': 5.37, 'FGBE01-D8X0.5X30XM48': 53.239, 'FGBD07-D3R0.51050L': 4.286, 'FGBD01-68-D1025D1075': 58.132, 'FGBJ51-BH084': 398.32, 'FGBD07-D6R11550L': 7.072, 'FGBD04-TVJNR2525': 62.914, 'FGBDA2-SNMG120412E': 5.802216, 'FGBE01-D8XR2X100L-R': 12.428, 'FGBB09-TAP-5004': 10.18, 'FGBDA2-VCMT080204': 10.490946, 'FGBDA1-SC3AP100S': 5.956, 'FGBDA1-XPET0602AP': 14.923, 'FGBE07-833117XHD': 6.24, 'FGBD07-D2060150L': 133.21, 'FGBE01-8X60X4': 20.705, 'FGBE01-8R1.048C4T100': 196.452, 'FGBD06-R315D675L': 11.644, 'FGBJ10-C10K-STUPR08': 72.82, 'FGBJ15-518-HD': 1.664, 'FGBDA2-TCGT0902': 29.485, 'FGBD04-D24X15XD15': 110.66, 'FGBE01-00X4NUBXR005': 52.996, 'FGBJ10-D25.5R2X110L': 209.13, 'FGBE01-4XR0.5X16': 37.053334, 'FGBE01-KED1010D10X30': 47.593752, 'FGBE01-D11XR0.2': 70.52, 'FGBE01-11.6X3750-R': 17.890472, 'FGBJA1-C06K': 119.44, 'FGBDA1-NF-VNMX': 35.84, 'FGBJ51-BT30-45': 356.79, 'FGBA03-10.5X12X71': 110.1, 'FGBA01-10.5X15X80': 120.9, 'FGBE01-11X8.1R0.5A90': 91.205, 'FGBE01-2X6X6': 27.608708, 'FGBE01- D10X25H': 60.64, 'FGBE01-D8.4X15H': 107.692, 'FGBE01-D11XR0.5': 76.148, 'FGBDA1-WNMX080610SR': 21.255, 'FGBJA1-D50.5X2TXD32': 363.24, 'FGBDA1-RDCT10T3M0': 7.928, 'FGBE01-11.6X37-R': 15.101814, 'FGBDA2-CCMT09': 5.7, 'FGBA03-14.5': 19.660432, 'FGBEE11-16.5X90': 62.248555, 'FGBA03-3.8': 3.543, 'FGBDA2-SNMX-12508EN': 28.897431, 'FGBD04-CNMG120404': 14.066229, 'FGBC01-M12X1.75': 1.760564, 'FGBD01-4EN-D2520460': 18.06, 'FGBDA4-16ER14W': 15.99825, 'FGBD01-4EN-D1040100L': 23.06, 'FGBJ51-ER20-10TP': 6.002, 'FGBD04-TPGH-090204BE': 12.52, 'FGBD06-R4168D100L': 95.237492, 'FGBJ51-SLC12-06': 35.204, 'FGBJ51-SLC06-04': 37.16, 'FGBJ51-A-6-8MM': 36.103702, 'FGBJ51-A-10MM': 30.95132, 'FGBA03-5.1': 9.22059, 'FGBJ10-BT40XER32-70': 30.195, 'FGBJ10-BT40XER40-80': 34.0075, 'FGBJ09-2TXD16X150L': 157.5, 'FGBA03-5.7': 1.872, 'FGBA05-4X60': 49.694911, 'FGBD04-VBMT-160402VF': 10.105592, 'FGBA02-18': 3.23, 'FGBD01-2ED-8.218845': 52.726, 'FGBA02-10': 2.13, 'FGBB09-M6X1.0': 20.211165, 'FGBJ15-Z-M3.5X8': 1.1678, 'FGBJ15-Z-21': 3.071523, 'FGBA03-8.1': 3.383333, 'FGBA03-1.6': 1.155554, 'FGBJ10-BT40XER25-70': 29.53, 'FGBE07-D6605233.92.5': 13.145385, 'FGBA03-4.3': 4.142199, 'FGBJA1-SCLCR06-14': 115.55544, 'FGBJA1-SCLCR09-16': 24.458755, 'FGBJA1-C06J-STUBR-06': 60.698659, 'FGBJA1-C10K-STUBR-09': 86.517357, 'FGBD07-4ENR16D50L': 14.164, 'FGBJ15-Z-WTN-33-20': 5.113934, 'FGBD04-CCET030101R': 9.264043, 'FGBZ01TC-30': 280.831398, 'FGBJA1-SDQCR07-13': 88.8888, 'FGBJA1-BAP300R-17160': 26.59572, 'FGBD01-4EN-D5.62575L': 110.739171, 'FGBJ50-SH0616-100': 43.445086, 'FGBD04-GBA43R200-100': 25.835595, 'FGBD04-VBMT160408': 10.581251, 'FGBE07-D5.3581280': 71.377706, 'FGBDA4-3ER1.0ISOVKX': 22.62, 'FGBA03-1.7X25X50': 0.714925, 'FGBJ51-KS-10.1X42L': 90.698744, 'FGBE07-5.0535936T': 180.013415, 'FGBJ51-44.2X18.5': 111.920504, 'FGBE07-D10.7511.45': 129.4, 'FGBE07-D14.2514.95': 289.218, 'FGBB01-T1/8-28': 43.776, 'FGBD04-GBA43R300-010': 35.0328, 'FGBE07-419756T': 19.56696, 'FGBA03-10': 15.609465, 'FGBA03-10.8': 7.055414, 'FGBJA1-XSZECR4232P': 129.169038, 
        'FGBJ10-BT50A31.75-45': 52.9825, 'FGBJ51-BT50XER20-200': 99.05249, 'FGBD01-4EN-D5.12570L': 54.869964, 'FGBJ15-Z-C-6': 0.988, 'FGBD01-4EN-2870150L': 92.71521, 'FGBA03-2.5': 0.904, 'FGBD04-TNMG16044-DM': 15.5332, 'FGBJ51-16.7': 126.943835, 'FGBD06-R1X2X2X20': 13.876664, 'FGBJ11-TVL-40': 166.958772, 'FGBD01-2EN-G122-090F': 89.472, 'FGBE14-10.31681274': 59.28849, 'FGBD01-4EN-140550100': 77.373263, 'FGBJ15-Z-VN16': 5.734972, 'FGBJ50-NC16-10': 14.053568, 'FGBJ50-NC16-12': 14.053568, 'FGBA03-15.5': 32.511666, 'FGBDA3-16IR11BSPT-TF': 15.737403, 'FGBA03-1.4': 0.939685, 'FGBD01-4EN-D10.13580': 227.849982, 'FGBE14-3.2X5.9X6X37': 23.592427, 'FGBJ15-Z-LC-42N': 5.013145, 'FGBJ10-BT40M16-063': 82.822068, 'FGBDA2-AOMT-120420': 51.951, 'FGBJA1-SBJ-1625-90L': 48.705579, 'FGBJ09-MFH16S16032T': 315.63, 'FGBDA2-LOGU03010ER': 12.9998, 'FGBJ11-MD29-A32-200': 118.034241, 'FGBDA2-SNHQ120508L': 82.077, 'FGBD01-4EN-123075': 58.516, 'FGBJ09-MRX32-S32-12': 146.619988, 'FGBDA2-SEHT1204AFSN': 10.807, 'FGBJ15-Z-KVN-32': 8.446688, 'FGBJ15-Z-CS20': 0.865, 'FGBJA3-EWLNR2525M08': 40.41, 'FGBA03-30': 57.465, 'FGBDA3-14-1.5ISO': 85.563855, 'FGBJ09-D62.1X25XR3': 309.785034, 'FGBD04-LOMU100408ERS': 21.959508, 'FGBD04-22ERN60': 23.268, 'FGBB09-M8-ISO2/6H': 103.476888, 'FGBJ11-BT50LBK6-90': 69.978, 'FGBK02-TPGH080204L-Z': 7.629302, 'FGBDA2-LNGX120508SR': 14.116088, 'FGBA03-2.1': 0.9163, 'FGBD01-4EN-14.250100': 255.5235, 'FGBD01-2EN-81560': 21.148057, 'FGBDA2-AXMT-123508RG': 8.527142, 'FGBD04-DNMG150404MU': 13.423872, 'FGBD01-2EN-1R252050': 15.043087, 'FGBJ15-Z-SB-40125TRN': 1.844826, 'FGBD01-4EN-1R8D50L': 41.244, 'FGBD01-4EN-8DX75L': 38.916, 'FGBB09-M8X1.0': 17.478428, 'FGBD01-4EN-13.530150': 379.63, 'FGBJ51-SMB25': 241.17128, 'FGBD01-4EN-8.52575': 111.175528, 'FGBA03-6.6': 5.542, 'FGBD01-4EN-G104-090F': 77.82, 'FGBJ52-M2-22': 29.755, 'FGBJ09-26A2R080B25': 100.3, 'FGBC01-PT1/2X3/4': 199.74, 'FGBJ15-Z-SB-4090': 3.675, 'FGBJA1-SBJ-16-14K': 25.94, 'FGBD01-4EN-10.325100': 154.8, 'FGBD01-4EN-12.125150': 178.404, 'FGBE10-3XD15.5C25': 282.93, 'FGBDA2-TPGP080204EL': 42.052242, 'FGBJ51-CBI6': 181.943333, 'FGBJ51-ER32-HSS': 8.638, 'FGBDA2-SPLT060304': 12.95, 'FGBD01-4EN-8.975150': 167.184, 'FGBJ10-BT40XSKS10-12': 103.44, 'FGBA03-12X70X100': 240.74, 'FGBA03-4.9': 3.286, 'FGBD01-4EN-1.5R3D75': 12.943333, 'FGBA03-8.5X150': 24.5172, 'FGBA02-20X300': 4.98, 'FGBA03-11X71X118': 503.244475, 'FGBD01-4EN-82060L': 40.25604, 'FGBC01-1X2-REX': 186.06, 'FGBA03-3.4X66': 43.230828, 'FGBDA2-TNMG-160408MS': 10.296, 'FGBB01-1/8-27 NPT': 88.616619, 'FGBD01-4ENL-D080-L100': 96.389865, 'FGBJ51-BT40XER16-150': 70.15, 'FGBA03-5.1X44X82': 102.009864, 'FGBJ51-BT50XSBLC6-70': 173.31, 'FGBD01-2EN-8.861103': 101.537, 'FGBJ51-BT40XSKS16-16': 69.77, 'FGBA05-30X90': 72.793334, 'FGBD04-CCMT09T308PP': 11.39, 'FGBD01-4EN-2030150': 229.848, 'FGBA03-16X40X115': 224.2575, 'FGBB01-EUROPA-1/2PT': 29.79, 'FGBHB601-WEZ111025EL': 1575, 'FGBD01-4EN-D8.5S8150': 167.748, 'FGBD01-4EN-D8.9S8150': 167.754, 'FGBJ51-BT50SRK 8X100': 459.61, 'FGBJ51-BT40XER20-100': 59.94, 'FGBB09-SP-OX-M5X0.8': 10.988, 'FGBD04-VCMT080202FM': 14.468253, 'FGBJ51-BT40XER32-90': 30.46, 'FGBE10-SP09T': 280, 'FGBE10-37X25DX120L': 280, 'FGBD04-SPMT09T308NUS': 9.21, 'FGBJ11-BT50XLD32-135': 396.97, 'FGBJ11-BT50XER32-100': 121.17, 'FGBJ10-C4EM12X75E': 273.44, 'FGBD01-2EN-2R4D50LY': 5.381, 'FGBE14-0.3X40XD3.175': 8.042, 'FGBD01-40HP-008H': 47.64, 'FGBJ11-BT50XR20A-150': 114.346666, 'FGBJ51-BT50ADS12-100': 100.068889, 'FGBJ51-SLC20-11MM': 27.0825, 'FGBJ51-SLC20-15MM': 27.083333, 'FGBHB201-PCD-D7.5H8': 3246.909824, 'FGBHA301-M8X1.25': 83.448, 'FGBJ10-C5-22110-11': 371.66, 'FGBD04-CNMG120412-MU': 22.165976, 'FGBD04-16T304-MM2015': 19.186, 'FGBJ51-SLC12-19MM': 20.936263, 'FGBJ11-BT50XLC12-100': 97.222222, 'FGBJ50-PL2020-12-01': 108.555, 'FGBJ51-BT50SBL20-125': 100.07, 'FGBDA2-D0.5X0.25X50L': 8.882, 'FGBJ10-3E9MS40A20-7T': 172.953333, 'FGBD01-4EN-D1X3X50LY': 3.906, 'FGBD01-4EN-1R8D100LY': 16.998, 'FGBD01-4ENR110D100LY': 26.916667, 'FGBJ51-NBC13-8AA': 43.9, 'FGBJ51-C25-8': 30.891667, 'FGBJ51-C25-16': 30.4, 'FGBJA3-PTFNR2020K-16': 34.19, 'FGBJA3-S16QSTLPR1118': 58.6, 'FGBZ02-LD-BT40A': 53.75, 'FGBD01-4EN-D3.0X50L': 15.894, 'FGBH35-8-3X16': 1.300428, 'FGBD01-4EN-D6-75L-C': 66.88, 'FGBD04-SDUCL13080-HP': 1117.2, 'FGBA01-9.2X67X127X10': 76.3932, 'FGBY02-4EN-D060-L055': 18.558052, 'FGBJ10-CB3-1210-90': 194.95, 'FGBDA2-3T1020-8.0': 234.099999, 'FGBDA2-3T1020-R1.0': 201.87, 'FGBD04-TPS-63': 120.275, 'FGBD01-4EN-10R075L': 19.35, 'FGBD04-SNGW1204R04': 50.227989, 'FGBD01-4EN-1214TF': 124.02, 'FGBE07-4.06X28X4.5': 133.5067, 'FGBJ10-RF123T06-BM': 257.82, 'FGBJ51-MY171ESB-R': 194.18, 'FGBA01-7.4X8X53X91': 111.156, 'FGBJ10-VB1302-F1125': 38.821766, 'FGBJ10-SBT40XSBLC20': 126.123478, 'FGBD04-PTFNR27140': 386.22, 'FGBD01-1EN-10R1-150L': 54.538, 'FGBD04-LG123H1-0200': 151.912, 'FGBJ10-MS63TX27': 139.433334, 'FGBJ10-D15.7X115L': 284.59, 'FGBJ10-D5X57LXS6-4F': 66.64995, 'FGBD04-VNMG160402NSU': 17.8308, 'FGBJ10-ODGT050408N': 33.934686, 'FGBB02-M10X1.5-OH5': 37.274505, 'FGBA03-5.5X6X57': 260.886376, 'FGBD04-DVLNL2020K-16': 138.82, 'FGBH69-2TX25DX150L': 257.73, 'FGBD01-4EN-8.3X22X75': 359.205595, 'FGBJ10-2EXS40/15T': 174.16, 'FGBD01-4EN8R1X75LY': 31.769, 'FGBD01-2EN-DS20XDC19': 60.62, 'FGBD01-4EN-0.2RX50': 45.78, 'FGBA03-1.82': 52.32, 'FGBD01-4EN-EL20-10.0': 201.398, 'FGBD01-4EN-11X12X30': 135.214224, 'FGBJA6-MGEHR2525-2': 30.255, 'FGBD01-4EN-8X8X30': 110.586, 'FGBJ51-D25.00': 324, 'FGBB01-M13X24X146': 305.22, 'FGBJ11-D50-22-SN': 221.052, 'FGBA03-9.6': 5.376, 'FGBD04-STGPR1616H': 67.08, 'FGBA03-8.0X250': 18.84, 'FGBJ10-NBS20120NRA': 549.26, 'FGBD01-2EN-5.5RX11': 193.548, 'FGBJA3-MVJNR2020K16': 85.4, 'FGBDA2-GDM2020N': 32.508, 'FGBE07-3X30X80': 4.346, 'FGBD04-TR-V13PBR32': 314.68, 'FGBJ11-D100-32-CN': 316.908, 'FGBHB101-D77W10H50-R': 2203.850001, 'FGBJ51-ER32-4-5': 7.506, 'FGBA05-4.2X66L': 139.995, 'FGBJ10-MST100TD32': 163.33, 'FGBJ10-BT40XSBL12130': 94.59, 'FGBJ51-ER16GB-M6': 43.24, 'FGBD01-6EN-D60X100L': 525.8271, 'FGBJ15-Z-SPS6V': 4.324, 'FGBB09-M24X3.0': 37.085, 'FGBJ51-BT40SLK12-45': 193.775, 'FGBJ15-Z-JKM445': 13.0668, 'FGBA03-6.1X100': 5.22, 'FGBJA3-EVJNR-2525M16': 43.9425, 'FGBD01-4EN-0.5R3D50': 5.509, 'FGBD04-CNMG120408MM5': 6.1728, 'FGBD04-XPET0502AP': 23.9036, 'FGBD04-SCET050204': 23.798952, 'FGBJ51-ER32-170': 64.768, 'FGBJ51-ER25-090': 58.6, 'FGBD01-2EN-D25XTL115': 1719.57, 'FGBD04-803DX15.5XS25': 635.955, 'FGBD06-R1.5XD25X110L': 676.56, 'FGBA03-4X66L': 59.434286, 'FGBD04-14.7XC20X125L': 105.82, 'FGBD04-LPKU050204PNR': 39.307504, 'FGBD01-2EN-D24.8XC25': 1288.05, 'FGBE07-7.5X70L': 1106.31, 'FGBD01-4EN-8X50X100': 245.039484, 'FGBD01-4EN-16X90': 269.1465, 'FGBHB102-D24.8AP23-R': 391.36, 'FGBD01-4EN-8X8X25': 36.92, 'FGBA03-10X250': 14.32, 'FGBJ15-Z-BT40-15': 6.239, 'FGBD04-V13JBR2020K': 131.78, 'FGBD01-4EN-D160L080R': 47.656146, 'FGBD01-3EN-D16X100': 59.013333, 'FGBD01-4EN-7.6X8X76R': 26.0295, 'FGBD01-4EN-8.32275R': 14.847621, 'FGBD04-4NHT060315R': 40.413933, 'FGBJ10-HSK-ER16X160': 241.97, 'FGBJ10-HSK-ER32-160': 272.934706, 'FGBJ52-CKB3-EWN3260': 128.865952, 'FGBJ51-D32X100L': 34.27, 'FGBA03-5.6X30X80L': 73.113822, 'FGBA01-TACSD0195': 7.79, 'FGBJ51-ER32-D7': 9.203, 'FGBB16-M6X1-6HX8': 29.6336, 'FGBA03-6X90X150': 96.78, 'FGBB16-M6X1-6HX': 13.753131, 'FGBD01-4EN-D10X75L': 32.971667, 'FGBB16-M6X1-T626': 67.162858, 'FGBA03-5.58X82': 159.7785, 'FGBD04-ASR0620C2050': 85.165, 'FGBD01-4EN-14X80X200': 431.37, 'FGBJ10-HSK-FMB22X200': 341.11, 'FGBJA1-20-SCLCR06-25': 54.44, 'FGBD04-DCLNR2020K12': 77.78, 'FGBJA60-CNMG120408': 40.444, 'FGBD01-4EN-8X30X80': 54.094, 'FGBF01-GSB550': 40.69, 'FGBA03-10.6': 7.414, 'FGBD04-SIGER1010B-EH': 120.18, 'FGBJ10-HSK-ER16A160': 
        224.033333, 'FGBD03-6NGU060408RM': 31.240612, 'FGBJ11-BT50LBK3-125L': 119.8, 'FGBJ10-BT40XSBL20-170': 147.618, 'FGBD04-SAE-50': 48.82, 'FGBA03-5.58X82R': 42.715521, 'FGBD01-2EN-4R8100': 16.525, 'FGBDA2-APMT-160416': 29.258668, 'FGBD01-2EN-1.5R3D50LY': 5.381, 'FGBD01-4EN-11.6X37': 227.537584, 'FGBA03-5.6X82': 128.437536, 'FGBD04-3T0815-1.0': 125.831514, 'FGBD01-4EN-HAR100M': 126.192, 'FGBD06-68-D2R150L': 6.138, 'FGBD07-68-D6R12075L': 31.76, 'FGBD06-68-D3R1.550L': 11.536, 'FGBD06-68-R0.55D450L': 6.562, 'FGBHB201-PCD-7.5H8R': 1170, 'FGBHB102-D24.8AP23R': 1436.4, 'FGBHB101-D77W10H50R': 2447.4, 'FGBD01-4EN-8152590': 179.124, 'FGBJ51-11.1X36X25': 1061.195, 'FGBA03-5.6X82R': 43.503951, 'FGBD06-R1.550L2F': 4.772, 'FGBD01-68-D412754F': 10.578, 'FGBD07-68-D10R135100': 61.852, 'FGBA01-26-HD': 64.28, 'FGBD04-LNPU110408SR': 38.39326, 'FGBD04-VNMG-MUHD': 5.1971, 'FGBD01-2EN-B051A08R': 76.852768, 'FGBD01-D2076R.045D12': 124.89675, 'FGBD01-8(0.5)X50X100L': 157.286214, 'FGBA01-5.6X82R': 11.612866, 'FGBA03- 5.1X35X82L': 226.072512, 'FGBJ15-Z-M6X1.0P-603': 2.573, 'FGBA01-3.8X23X74X4': 238.21112, 'FGBD06-R315D675L2F': 11.376, 'FGBA01-D7.6X8X114L': 164, 'FGBD01-D10X50XD10': 63.036, 'FGBA02-12-01': 1.94, 'FGBJ10-BT50XSFC4-100': 289.831, 'FGBD07-D4R1X10XD4': 15.078, 'FGBD07-D4R0.510D450L': 5.7, 'FGBJ51-SDC12-8-HD': 13.88, 'FGBD01-D6R125100L4F': 9.013333, 'FGBD01-D10R135150L': 34.763333, 'FGBJ10-BT50FMB22-150': 83.973333, 'FGBDA1-J01-R01-0': 1002.72, 'FGBA03-3.455X23X4-R': 9.995266, 'FGBE01-11R0.5X2.65': 79.255, 'FGBJ51-11.1X29.7X26': 290.480134, 'FGBA03-9.2X10.0X61-R': 10.86, 'FGBDA2-TPKN1603': 9.117952, 'FGBD01-D090-R': 14.564, 'FGBDA1-CCMT-DT15F': 7.329, 'FGBB09-1/8-27NPT': 115.653334, 'FGBJ15-Z-US1745T06P': 5.86248, 'FGBD04-D61.8D6250C25': 254, 'FGBJ51-ER16ES-5': 10.683, 'FGBJ10-BT40-ATC': 480.36, 'FGBA03-11.8X55X100-R': 15.456, 'FGBD07-68-D3R0.510D4': 15.9, 'FGBA03-8XX8X41X79-R': 12.78, 'FGBE01-D10XR2X100L-R': 30.086, 'FGBD04-EZGR2575100': 87.74, 'FGBD01-D64X8XR1.5': 502.685, 'FGBD04-RT530.21': 1366.6, 'FGBJ15-Z-M5X12-HD': 1.6585, 'FGBE07-20X60X195XHD': 20.77, 'FGBE01-D10X32X75L': 31.702, 'FGBB01-M8-ISO2': 64.806666, 'FGBD07-D1035150L': 33.525, 'FGBJ10-S12M-SVJCR08': 74.91, 'FGBD07-D8R145150L': 31.365, 'FGBB01-M10X1.25-HD': 17.248, 'FGBJ10-D25R1X110L': 213.99, 'FGBE07-CRM-HV-R': 82.44, 'FGBD01-P20XD3X6T': 30.939224, 'FGBE01-D11X1.94': 79.1758, 'FGBJ51-ER40-25-HD': 10.77, 'FGBE01-D8R0X75L-R': 6.225, 'FGBJ10-D26R1X110L': 106.6975, 'FGBD01-4EN-4X90X150': 82, 'FGBE01-D6R1X50LX4F-R': 4.995, 'FGBD06-55-R520D10100': 23.11, 'FGBA03-6.2X34X79X8': 71.84, 'FGBA01-D5.1X92L': 3.646, 'FGBE01-8X19X80X8': 54.54, 'FGBE01-4X6X13X55': 30.473012, 'FGBB01-M12X1.75TQ': 42.542024, 'FGBDA1-ADMX160630SR': 19.188, 'FGBE01-16R1.5X35': 155.273334, 'FGBD07-D10R5X30X150L': 48.77, 'FGBB01-M12X1.75-C': 30.454034, 'FGBJ10-BT40AST10090M': 88.33, 'FGBB01-M6X1.0STD': 58.91, 'FGBA01-4.4X47X86': 25.133334, 'FGBDA2-TPGH09': 9.446, 'FGBJ51-1-16JT6': 15.905, 'FGBDA2-CCMT-060204N': 10.58, 'FGBD01-2EN-G105-083': 90.576, 'FGBD01-4EN-D110-L075': 134.889708, 'FGBA03-11.5': 23.36514, 'FGBA03-9': 8.386666, 'FGBDA2-CCMT-060204LF': 6.7811, 'FGBA03-5.5': 5.559891, 'FGBA05-5X60': 18.522, 'FGBA03-6': 8.194376, 'FGBE-45': 89.149686, 'FGBD01-4ENHSS-4X60': 14.98, 'FGBDA2-TNMG-160404P': 3.422294, 'FGBDA2-DCMT-11T304LF': 4.822444, 'FGBD04-CNMG120408': 7.2369, 'FGBA02-8X160': 1.385, 'FGBA02-12X160': 1.625, 'FGBC01-M8X1.25': 9.825816, 'FGBB03-M4X0.7': 0.411711, 'FGBA11-10': 2.097122, 'FGBDA2-WNMG-080408MA': 4.260867, 'FGBD01-4EN-D41575L': 11.1074, 'FGBD06-R284D75L': 6.71442, 'FGBJA1-S40T-ECLNR12': 192.384667, 'FGBD04-CCMT-09T304-G': 4.468534, 'FGBJA1-KIGBAR3225-16': 148.887763, 'FGBA03-16.3': 24.839915, 'FGBB09-1/4-20UNC': 10.059434, 'FGBDA4-16ER2.0ISO': 53.25, 'FGBJ09-2TXD16X160L': 26.78574, 'FGBJ11-KSHR100B06': 403.97, 'FGBDA2-TBGT-060104L': 42.842456, 'FGBA03-5.2': 6.088299, 'FGBD04-TPMH-090204FV': 11.061009, 'FGBE07-D833501176T': 30.7245, 'FGBJA6-KGBAR25252215': 54.529496, 'FGBD04-GBA43R150-010': 33.715194, 'FGBD07-2ENR0.52D460': 10.013355, 'FGBA03-5.8': 8.050844, 'FGBA03-9.8': 16.064361, 'FGBJ15-Z-MC620': 2.714934, 'FGBJA3-SVJBR2525M16N': 45.651308, 'FGBA05-8X60': 17.482841, 'FGBJA2-SINR-3025S-16': 42.613643, 'FGBJ15-Z-SMV322': 9.59, 'FGBA02-18X200': 3.46, 'FGBDA2-SPMT-050204': 20.412, 'FGBDA2-RPMT1204M0EJS': 11.0764, 'FGBJA3-SDJCL-2525M11': 37.764572, 'FGBJ15-Z-M4-10-5': 1.593, 'FGBD01-4EN-D62060L': 47.437453, 'FGBD04-GY2M0250E125N': 23.318397, 'FGBD06-R4168D60L': 18.41648, 'FGBD01-4EN-8X24X65': 41.953334, 'FGBJA2-SNR-0013M-16': 48.05493, 'FGBA03-8.5': 11.676, 'FGBA03-14': 17.573745, 'FGBJA6-MGEHR2525-3C': 26.775, 'FGBE07-D8606254.92.5': 9.584461, 'FGBJ15-Z-BT40-60': 3.932086, 'FGBA03-5.4': 3.683658, 'FGBDA4-16ER1.5ISO': 16.239, 'FGBJA1-C08KSTUCR-09': 141.356751, 'FGBDA4-3ER1.5ISOVKX': 7.705729, 'FGBJ51-ER20-4': 4.9675, 'FGBA03-14.3': 19.154436, 'FGBD07-4ENR1.53D60L': 13.16367, 'FGBJ51-ER20-9': 6.349, 'FGBJ51-ER20-11': 4.848, 'FGBJ15-Z-WCS-IN': 13.282206, 'FGBJ15-Z-WSP-1': 1.586327, 'FGBJ51-A-8MM': 37.02, 'FGBJA1-TB20-S16-160': 76.373786, 'FGBJ11-KSHR200C16': 625.5592, 'FGBD04-MRMN300-M': 22.700955, 'FGBJA1-SDQCR07-16': 115.55544, 'FGBJ51-ER32-13': 6.566, 'FGBA05-3X60': 18.52, 'FGBJ10-BT30-ER20-100': 29.04382, 'FGBB01-PT3/4-14': 40.057915, 'FGBJ51-ER20-7': 6.628, 'FGBA03-6.8X34X78X8': 13.180187, 'FGBA03-6.9X34X78X8': 39.461898, 'FGBD04-GVFR250-020A': 51.464044, 'FGBD04-VBMT160404MG': 21.032586, 'FGBDA3-3IR1.0ISOVKX': 22.62, 'FGBDA3-3IR1.5ISOVKX': 23.761371, 'FGBJA1-SVPBR11-18AE': 156.91, 'FGBE07-5.0526936T': 45.446876, 'FGBE07-D9X80L': 193.938825, 'FGBJ10-BT30-ER40-80': 33.59, 'FGBJA2-SINR-2016S-16': 73.503206, 'FGBJ51-ER40-25': 8.202, 'FGBD04-TNGG160408R-S': 24.243, 'FGBJ51-30.8X17.5': 90.658392, 'FGBB01-3': 4.860718, 'FGBE07-YS12': 77.030354, 'FGBA03-10.7': 17.4, 'FGBJA1-S32S-EWLMR08': 225.33, 'FGBJ51-ER16-5': 5.164286, 'FGBJ10-BT40X312-73': 149.642697, 'FGBB09-M30X1.5': 92.1457, 'FGBA03-12': 7.2, 'FGBJ51-ER16-10': 20.102224, 'FGBD01-4EN-D8.23070L': 135.039, 'FGBA03-7.4': 24.535176, 'FGBJ15-Z-CS80': 2.441, 'FGBD01-4EN-3212112L': 46.357605, 'FGBJ51-26.9': 140.303992, 'FGBJ15-Z-CP50-25': 2.32323, 'FGBE07-8.2451206T': 276.196529, 'FGBJA1-CBS-308': 17.747586, 'FGBI02-BT-40': 1.4461, 'FGBD01-4EN-13.745100': 74.597924, 'FGBB09-M3X0.5': 
        18.689025, 'FGBJ10-BT50XSCK6X85': 93.143333, 'FGBJ12-SEB14N-09-TP': 31.13, 'FGBE14-14.4X24X12X90': 94.42241, 'FGBJ15-Z-LL-2N': 3.152837, 'FGBJ10-BT40XSCK6-55': 79.139155, 'FGBDA4-16ER6RD': 34.357158, 'FGBJA1-SBJ-1640-90L': 48.705579, 'FGBJA3-SEL-2020K-16': 46.072845, 'FGBJ15-Z-AI16': 6.62, 'FGBJA3-MVJNR2525K16': 37.731466, 'FGBJ11-AQXR322-MD29': 27.994738, 'FGBD01-4EN-15.51695': 59.236, 'FGBJ09-DSC-100.10.12005': 359.80698, 'FGBJA3-MVJNR3232P-16': 78.98202, 'FGBJA3-EVVNN2020K16': 87.01, 'FGBJA1-A-WBST150': 114.08514, 'FGBJ15-Z-SB-2050TR': 1.930672, 'FGBJ09-TB26-S20-130': 59.236515, 'FGBJ15-Z-CPS-6V': 5.704257, 'FGBJ51-ER20-13': 16.4546, 'FGBD04-TCMT110204UF': 10.53914, 'FGBD01-4EN-5.140100': 66.48069, 'FGBJ09-D39.9X20': 302.64, 'FGBDA2-P26339R25': 8.0298, 'FGBJA1-S16NSVZBR11': 72.54, 'FGBDA2-LNGT3030NLS': 6.362441, 'FGBJ09-29A1R042B25': 290.07665, 'FGBDA2-PNMU-0905XNER': 15.683, 'FGBJ50-EC1608': 32.974101, 'FGBJ15-Z-BT50': 21.57965, 'FGBA03-3.9': 2.176, 'FGBA03-2.7': 0.9, 'FGBA03-2.2': 0.9163, 'FGBD01-4EN-D8.752515': 102.8, 'FGBD01-4EN-D4.565100': 131.86344, 'FGBD01-4EN-D8.652515': 154.919325, 'FGBJ10-BT50XFMB27-20': 147.413628, 'FGBD01-4EN-6X50L': 29.004, 'FGBD01-4EN-44075L': 28.28, 'FGBH36-3D-S': 48.73, 'FGBJ15-Z-SVN-32N': 6.870682, 'FGBD01-4EN-1R4D50L': 19.864, 'FGBB09-M14X2.0': 21.01, 'FGBB09-M16X2.0': 13.48, 'FGBD01-4EN-8DX100L': 42.728, 
        'FGBJA1-S16Q-SCLRR09': 31.862033, 'FGBD01-4EN-3.282575': 34.266, 'FGBH36-3D-TB869': 65.87, 'FGBD01-4EN-0.2R11D80': 459.648848, 'FGBD01-4EN-0.2R10D75': 231.065, 'FGBJ12-C539137A12048': 693.938, 'FGBD01-4EN-6R12D100': 99.308, 'FGBD01-4EN-D41065': 218.21688, 'FGBD01-4EN-1R8D75L': 49.805, 'FGBD01-4EN-D142490': 83.735, 'FGBA02-25X300': 9.27, 'FGBB09-M10X1.5-OH5': 155.4828, 'FGBJ51-ER40-6': 8.744, 'FGBJ09-SS25-DRV190M': 139.45, 'FGBJ51-ER160H-10': 29.26, 'FGBE07-D13.29225754T': 177.432, 'FGBJ11-DAT50XSBJ16': 389.105, 'FGBJ51-SKS16-11': 6.4375, 'FGBJ51-SKS16-13': 6.4375, 'FGBDA2-WDXT052504G': 19.53203, 'FGBJ51-BT50-CKB5-63': 235.0775, 'FGBJ51-ER25-15': 5.204, 'FGBD01-4EN-1R6D100L': 42.696, 'FGBE11-S2-18T3': 157.5, 'FGBD01-4EN-2D2C50L': 12.847, 'FGBA03-8.5X40X79': 111.2825, 'FGBD01-4EN-3R6D50L': 9.245, 'FGBDA2-LG123L1-0200': 186.36566, 'FGBDA2-WNMX-060408EM': 21.01043, 'FGBD01-4EN-7.620100': 101.801776, 'FGBJ15-Z-3007-T09P': 2.0784, 'FGBH36-21CZA210': 11.451, 'FGBJ51-HUC08-06': 69.408, 'FGBD01-4EN-2R4D50L': 15.888, 'FGBD01-4EN-8.925150': 84.868, 'FGBDA2-LG123H1-0200': 178.16914, 'FGBD01-6EN-102275': 93.75, 'FGBJ51-C10XSLC6-150': 48.982, 'FGBJ51-BT40XFMB27-90': 32.28, 'FGBA03-6.1X150': 2.639, 'FGBJ51-BT40XER16-105': 29.84, 'FGBJ09-S12M-08-D16': 34.68, 'FGBJ51-BT40XC32-65': 105.66, 'FGBJ15-Z-CS30APT-8': 0.6502, 'FGBJ15-Z-S40T': 1.0707, 'FGBE07-6X48X93': 8.196, 'FGBD01-4EN-1R10D100': 27.2, 'FGBD01-4EN-2R4D75LY': 8.275, 'FGBDA2-D0.2X10': 6.849, 'FGBD01-4EN-6X75LY': 19.808, 'FGBJ51-ER32-18': 13.146666, 'FGBA03-3.4X21X4DX74L': 110.528, 'FGBJ10-S32S-DUCR11': 156.51, 'FGBJ10-HWLNL-M0604': 97.53, 'FGBA03-8.8X61X98': 37.1667, 'FGBDA2-D3X75L': 8.192, 'FGBDA2-D4X1X75L': 20.452, 'FGBD04-TCMT16T308': 39.525332, 'FGBD01-4EN-D090-R': 24.550044, 'FGBA03-3.4X28X66L': 183.230445, 'FGBJ10-C5-MVUNL-27140': 448.19, 'FGBZ02-C5-8T': 2317.242, 'FGBJ51-48OD-21': 110.76, 'FGBJ09-SVJPR08-16AE': 306.8, 'FGBJ09-SVJCR08-16A': 161.8, 'FGBD04-TDT3E-TT5100': 29.8986, 'FGBJ11-BT50XLC12-125': 91.21, 'FGBJ11-BT50XKS16-165': 133.68, 'FGBD01-4EN-10R160L': 35.652, 'FGBDA2-D1X0.5X50L': 5.546, 'FGBJ10-3ES40A20-7T': 172.953333, 'FGBJA3-A12MSVJPR816A': 153, 'FGBJ15W-BT40': 16.255, 'FGBZ02-LD-BT50A': 86.69, 'FGBE14-0.3X20XD3.175': 7.607, 'FGBDA2-AC1030U': 7.369, 'FGBJ10-TF9046322R-06': 543.38, 'FGBJ10-TF907125-40R': 979.52, 'FGBJ10-S25T-SDUCR11': 149.76, 'FGBJ10-3P-TE90-L200': 318.58, 'FGBA03-3.4X25X33X87L': 142.286342, 'FGBF01-DCD996M2': 272.33, 'FGBD01-4EN-7.6X8X76': 388.170684, 'FGBD01-4EN-6R0L75': 7.533, 'FGBF01-GO-GEN2': 40.47, 'FGBJA1-S25S-MWLNR08': 78.026666, 'FGBD04-APGT1135PDER': 13.9365, 'FGBJ51-MY173ESCR26.2': 343.92, 'FGBJ51-MY171ESBR10.2': 194.18, 'FGBD01-4EN-EL20-3.0': 25.512, 'FGBJ51-SSC25-04MM': 11.44, 'FGBJ51-SSC25-06MM': 11.44, 'FGBJ51-SSC25-10MM': 11.44, 'FGBJ10-SCK2940-C': 175.72, 'FGBJ11-BT40XNBH2084': 408.12, 'FGBJ52-CB3-25': 90.93, 'FGBJ10-BBT40-NBS20': 540.48, 'FGBJ51-D12.4': 323.78, 'FGBD04-DVLNR2020K-16': 142.72, 'FGBD01-2EN-1R0.5X50L': 6.027, 'FGBD01-2EN-2R1X50L': 6.935, 'FGBB16-M10X1.5-OH5': 92.659832, 'FGBD01-6EN-35X3X120': 79.78995, 'FGBJ51-BT40XFMB22-45': 30.81, 'FGBJ51-171E-42X94': 260.66, 'FGBY02-2EN-19.9X80': 65.47, 'FGBJ10-TF906100-32R': 410.03, 'FGBJ10-A20XS200LXS32': 664.693334, 'FGBJ10-NBS13105NRA': 516.75, 'FGBD01-4EN-45-60L': 280.548702, 'FGBJ10-ASR08-090': 130.243, 'FGBD04-D30.6XS25X200': 126.71, 'FGBE01-15.0X4TX16D': 186.66, 'FGBJ51-SLC25-25': 43.027333, 'FGBJ10-BT40HSC10-090': 259, 'FGBJ10-BT40HSL08-90S': 266, 'FGBJ10-BT40KCH25-090': 378, 'FGBA03-8.6X150': 7.41, 'FGBJ51-BT30FMA22-45': 31.726667, 'FGBJ51-BT30XER25-50': 31.351667, 'FGBJ51-CR12-8-80': 132.58, 'FGBD01-4EN-25X75X10': 145.50552, 'FGBJ15-Z-5/16X24H': 6.5336, 'FGBD01-4EN-6X100X60': 246.92, 'FGBJA2-SINL-1210-11': 30.89, 'FGBD01-2EN-D32X110L': 1388.04, 'FGBB16-M6X1-HP-NRT': 39.66, 'FGBJ51-BT30XER20-50': 131.8075, 'FGBJ51-ER20-070': 53.28, 'FGBJ10-6NTF90-10170': 1836, 'FGBD01-4EN-R02D6L75': 202.233024, 'FGBD04-HNPJ0905AN': 52.64042, 'FGBD01-2EN-0.5R4X50': 6.614, 'FGBB09-M5X0.8-100L': 18.32, 'FGBD01-4EN-1.8X5X40': 33.0699, 'FGBD01-4EN2R0.5X50LY': 5.602, 'FGBJ15-Z-CSB0617T': 
        3.0634, 'FGBD01-6EN-D64X8X120': 218.82, 'FGBD01-4EN1R8D100L': 25.078, 'FGBJ51-SLC6-5': 37.161, 'FGBA03-7.4X45CX87LR': 25.584768, 'FGBA01-9.2X61X10-R': 26.474768, 'FGBD01-4EN-1225120R': 15.974222, 'FGBD04-D15X200L-SC05': 249.3156, 'FGBD01-4EN-12.425-R': 24.3, 'FGBD01-4EN-D4R1X75L': 10.242, 'FGBD01-4EN-4X90X110': 333.016962, 'FGBJ10-BT40XSBLC6-130': 58.142609, 'FGBD04-14X50X200L': 241.616, 'FGBB16-M6X1-L6920': 49.275, 'FGBJ51-ADS06-06MM': 52.11, 'FGBJ51-ADS12-12MM': 57.17, 'FGBJ51-ER16-06MM': 36.56, 'FGBJ51-BT40FMC27-60': 48.49, 'FGBA03-5.55X28X72': 45.9625, 'FGBD04-D6X150L': 79.192, 'FGBA03-5.55X82X6S': 116.11005, 'FGBA03-9X90X150': 123.765, 'FGBD04-TPMH080204SV': 8.308, 'FGBJ51-TCS12-M4': 25.63, 'FGBJ51-TCS12-M5': 25.63, 'FGBB16-M6X1-TIN-LT': 72.38, 'FGBD01-4EN-R5.5X100R': 95.44446, 'FGBA03-20-INOX': 12.71, 
        'FGBJ51-ASD016-16': 29.38, 'FGBD04-DCLNR2525M12': 89.44, 'FGBD01-4EN-D8X100L': 30.684, 'FGBD01-4EN-8X20X70': 52.518126, 'FGBJ15-Z-SINR-AE16': 4.4395, 'FGBJ15-Z-AL16': 4.4395, 'FGBJA1-D25-6': 26.69, 'FGBJ10-HSK-ER25-160': 228.873333, 'FGBD04-25X150LX4T': 111.813333, 'FGBD04-39.8X3TX120L': 624, 'FGBD01-2EN-0.5R1450L': 6.229, 'FGBD04-CCMT09T304E': 6.5856, 'FGBD04-BAP400RC32': 46.85, 'FGBJ10-AFM90C-TP16': 58.798, 'FGBJ51-00026690A': 546.325, 'FGBD04-WNMU080608': 15.6717, 'FGBJ11-3TS2560-7.0': 284.425, 'FGBA03-5.6X30X80LR': 26.712556, 'FGBHB201-TCD-D35X80R': 1920, 'FGBD01-4EN-4.02X0.2R': 152.49809, 'FGBD04-131010100': 107.416, 'FGBJ51-OZ25-4HD': 4.235, 'FGBJ51-OZ25-12HD': 4.235, 'FGBD01-4EN-9052590': 186.855, 'FGBD07-D2R1550L2F': 5.899, 'FGBD01-4EN-8.3X22X75R': 25.153875, 'FGBJ51-DC12-90-HD': 52.9, 'FGBA03-5.2-HD': 2.464, 'FGBD01-68-D1040100L4': 32.344, 'FGBJ10-16ER-AG60-HD': 11.2576, 'FGBD01-4EN-8R1H32': 74.8496, 'FGBD03-ODGT050408N': 39.768, 'FGBDA2-PR1535': 6.3778, 'FGBE04-80X70X6': 3.387, 'FGBB09-M6X1.0-HSS-E': 46.6695, 'FGBA01-2.4X4X20X55': 70.64, 'FGBJ10-BT40-FMB27150': 116.77, 'FGBD01-5X6X25X70': 85.8544, 'FGBD04-CXS-07TE': 209.112, 'FGBD04-BAP400R': 46.39, 'FGBA01-40-HD': 71.1, 'FGBB09-M6X1.0P': 484.44, 'FGBE04-8X18X8': 1.286667, 'FGBD04-SER2525M16': 14.6, 'FGBJ15-Z-M3.5X12-HD': 0.635, 'FGBD01-D39.2XR5.5': 205.34, 'FGBD04-MGEHR2525-5': 13.95, 'FGBD01-R0.75X6XD4': 11.507, 'FGBJ51-SDC12-12-HD': 14.11, 'FGBA03-D5.1X28XD6': 119.840436, 'FGBJ15-Z-M3.5L': 1.517, 'FGBE01-D8R1-H32-R': 8.909246, 'FGBJ10-BT30-C25-90': 62.233333, 'FGBD01-D10X30X75-R': 21.846, 'FGBE01-D2R144D50': 14.375378, 'FGBD01-4EN-4X90-R': 31.72, 'FGBD04-MB-A16-20-09': 146.42, 'FGBH36-D10-HD': 12.23, 'FGBA03-7X13HX140-R': 12.180064, 'FGBD04-MFH32-S32': 178.84, 'FGBE01-10R0.22A1575': 77.51765, 'FGBD04-C10K-STUPR09': 138.8, 'FGBE01-9X47X90L': 125.94, 'FGBJ10-TPGT0800202L-FFT9020': 16.962858, 'FGBE07-1.9995': 42.24, 'FGBDA1-CNMG120408E': 18.645, 'FGBDA2-VNMG080408': 7.710444, 'FGBD01-8.3X22X90-R': 9.586608, 'FGBD01-10X35X75/4-R': 8.938266, 'FGBD04-L10-JL-03': 88.08, 'FGBD01-D10R0.275/4': 83.588134, 'FGBJ15-Z-LSW32': 2.018, 'FGBJ51-ER32ES-6': 16.601, 'FGBJ15-Z-LW4B': 8.122, 'FGBD06-R520D10100L': 22.32, 'FGBE07-D10.15': 66.448, 'FGBF02-CB-100A': 1.8325, 'FGBE04-30X18X7': 2.08, 'FGBJ15-Z-SB-2050TR-01': 3.70884, 'FGBE01-D10R0X75L-R': 7.44, 'FGBJ10-25X25X160L': 103.995, 'FGBDA1-6NGUMSDEX021': 10.866938, 'FGBHB102-D15X40-R': 15.90916, 'FGBE01-D8R1X120L-R': 6.32, 'FGBDA1-CCGT60204': 18.792, 'FGBDA1-F35N4': 35.84, 'FGBJ15W-VTW-40R': 15.13, 'FGBJA1-D25X25X160': 99.533333, 'FGBB09-M5X0.8-C': 10.18, 'FGBE01-4X6X13': 15.23, 'FGBA01-4.3X5X32': 34.61, 'FGBB01-T34-R45H02E05': 217.17, 'FGBB01-M8X1.25X2.5': 21.641408, 'FGBD01-D2XA90': 41.064, 'FGBE01-D6.85X13H': 107.692, 'FGBDA1-LPGD200MO': 14.672, 'FGBD01-10X90X80L-R': 14.333334, 'FGBD01-10XR1X45-R': 14.453334, 'FGBI02-BT-30': 30.13, 'FGBDA1-WNMG08012E': 6.437, 'FGBB01-M10X1': 42.02, 'FGBDA1-ENMU100412ZER': 11.095334, 'FGBDA2-SNMG-1204I2N': 17.152665, 'FGBDA2-TPGT-090204L': 29.786466, 'FGBDA2-TPKN-32TR': 11.835, 'FGBDA2-TPKN-2204PDTR': 43.330824, 'FGBDA4-16ER-3.0ISO': 23.535, 'FGBA03-11.8': 385.493925, 'FGBB09-M12X1.75': 60.8952, 'FGBDA2-CCMT-060202N': 7.14813, 'FGBDA4-3ER-3.0ISOVKX': 21.393, 'FGBB09-M10X1.5': 24.949282, 'FGBE07-D10X75L': 834.882224, 'FGBC01-M16X2.0': 12.814648, 'FGBD01-4EN-D102575L': 24.507672, 'FGBDA2-APMT1135PDER': 3.308373, 'FGBJA1-KIGMR3225B2T6': 37.878805, 'FGBJA6-GYHR2525M00': 89.928603, 'FGBJ51-A-4MM': 37.02, 'FGBA03-7.8': 3.182, 'FGBJ51-ER20-8': 9.52, 'FGBC01-M14X2.0': 11.899316, 'FGBA03-5.6': 2.680968, 'FGBJ09-2TXD20X160L': 268.470316, 'FGBJ10-BT40XBYB19120': 222.158775, 'FGBJA6-MGEHR2525-1.5': 101.873334, 'FGBJA3-SEL-2525M16': 86.414196, 'FGBB09-M16X1.5': 317.12, 'FGBDA3-16IR1.5ISO': 17.394213, 'FGBJ15-Z-MLP46': 3.796893, 'FGBDA2-TNMG-160408MA': 21.677632, 'FGBJ52-C20XSBL6-150': 55.123569, 'FGBDA4-16ER1.75ISO': 33.6585, 'FGBJ15-Z-M2.5X6': 0.9552, 'FGBJ15-Z-M4-10-5 0-4': 0.9611, 'FGBD01-4EN-D9201075L': 163.496493, 'FGBJ51-A-7MM': 30.95132, 'FGBDA4-3HER14WVKX': 5.835894, 'FGBA03-12.7X90X152': 21.845182, 'FGBJ10-ER40XER50-85': 52.302159, 'FGBJ51-ER25-08': 11.055, 'FGBC01-1B-2B': 108.14, 'FGBE07-D8607285.92.5': 71.728457, 'FGBJA1-SCLCR09-18': 171.11094, 'FGBJ09-SVJCR08-20AE': 158.385192, 'FGBJ51-ER20-6': 9.696, 'FGBJA3-EVVNN2525M-16': 43.9425, 'FGBJ51-ER32-11': 11.538471, 'FGBJ51-ER25-11': 6.44, 'FGBD04-GER-200-010E': 34.874382, 'FGBJ11-KM100FMB326T': 82.423502, 'FGBJ15-Z-WN-1': 1.693726, 'FGBD04-VPGT080201M': 24.726, 'FGBE07-D20.2301506T': 492.078, 'FGBJ09-2TXD32X160L': 33.156525, 'FGBF02-19X17X280': 4.098, 'FGBJ10-BT30-ETP20-75': 29.04382, 'FGBJ10-BT30-ER16-60': 27.256508, 'FGBJ10-BT30-ER20-60': 28.150164, 'FGBJA1-S25Q-SVQBR16': 33.895318, 'FGBJ51-ER25-13': 5, 'FGBA03-15': 59.985, 'FGBJ51-A-STP-20': 106.52472, 'FGBDA3-3HIR11WVKX': 24.34614, 'FGBD04-VNFGR0830-10': 62.690001, 'FGBD04-GBA32R075-005': 27.087816, 'FGBD04-VNMG160404MS': 5.388329, 'FGBDA3-3IR1.75ISOVKX': 22.62, 'FGBJA1-S20Q-SVQBR11': 33.111078, 'FGBJA2-SINR-2420S-16': 78.1949, 'FGBJ15-Z-ER25': 10.051538, 'FGBZ01-01': 1.446733, 'FGBJA1-XSTGCR3825M': 167.439856, 'FGBJ52-C20XRE25-100': 31.009863, 'FGBA03-8.2CO': 4.897235, 'FGBA03-12.7': 26.64855, 'FGBJ15-Z-SFL-351B': 25.76569, 'FGBA03-16': 22.596092, 'FGBA03-12.5': 8.735487, 'FGBJ51-ER32-14': 15.615, 'FGBJ51-ER16-4': 4.9675, 'FGBD04-GVFR250-020B': 55.590168, 'FGBD01-4EN-D5X13X50L': 16.108, 'FGBD04-WCFN3A-AC830P': 13.11552, 'FGBJ15-Z-M8-U5': 0.876808, 'FGBA03-9.5': 14.55, 'FGBDA2-APMT-160408': 21.099894, 'FGBD01-4EN-12.32070': 130.4176, 'FGBH35-8-001': 0.856, 'FGBJ11-SBJ16': 278.468333, 'FGBJ51-13.1': 104.6918, 'FGBJ51-19.6': 140.303992, 'FGBD04-GBA43R185-020': 35.166, 'FGBDA2-SE1204-DC9030': 3.5134, 'FGBJ15-Z-CS70-21': 1.071, 'FGBDA2-XDKT-11T304FR': 51.2544, 'FGBA03-19.5': 30.78, 'FGBJ15-Z-TS-3S': 6.095529, 'FGBJ15-Z-CS60E': 2.163, 'FGBA03-6.3': 6.882246, 'FGBJA6-STFH26-3': 49.561348, 'FGBJ12-SEB30N11-TP': 35.880516, 'FGBA03-1.3': 0.939685, 'FGBA02-12': 0.95, 'FGBJ51-ER40-20': 40.83, 'FGBJ15-Z-LSP-2': 3.321647, 'FGBJ15-Z-C-5': 0.78982, 'FGBDA2-QOGT1651R-G1': 6.450198, 'FGBDA2-SPMX32PR': 13.164, 'FGBDA2-DA2000M-GM': 276.045, 'FGBJ12-SMB25SIC25-1': 245.72184, 'FGBJ15-Z-TN16-2': 5.19965, 'FGBJA3-EIQNR2525M16': 42.781928, 'FGBDA4-16ER150ISO-TF': 15.979407, 'FGBA03-27': 45.025525, 'FGBJA1-SBJ-1620-83L': 26.5275, 'FGBA03-10CO': 13.34, 'FGBDA2-LNGT3030NRS': 6.362441, 'FGBJ51-BT50XBYB29-15': 367.79, 'FGBJA1-KTNR2525M-22': 79.99, 'FGBD01-4EN-2035150': 234.86, 'FGBDA3-16IR14BSPT-TF': 21.016788, 'FGBJ51-BT50XER25-105': 61.44, 'FGBD01-4EN-D4104075L': 14.181, 'FGBA03-2.9': 0.943, 'FGBA03-3': 4.6114, 'FGBA03-2.4': 0.946, 'FGBD01-2EN-410100': 9.406067, 'FGBA05-40X60': 74.754912, 'FGBD01-4EN-D16.12515': 172.224, 'FGBD01-4EN-D101274': 100.28, 'FGBD01-4EN-430100L': 23.655146, 'FGBD01-4EN-2R0.5560L': 10.366368, 'FGBD01-4EN-13.7545100': 69.933975, 'FGBJ51-BT50XER32-100': 66.45, 'FGBJ51-ER25-06': 6.25, 'FGBB01-M8X1.25': 52.53648, 'FGBJ51-SLC12-09': 20.963636, 'FGBJA6-EGEHR-25B-3D': 122.94, 'FGBJA3-ETJNR-2525M16': 87.87, 'FGBJ51-SKS16-06': 6.4375, 'FGBD01-4EN-0.5R11D60': 199.6892, 'FGBJ51-BT50MLD32-135': 399.53, 'FGBD01-4EN-18.77X100': 322.8, 'FGBD01-4EN-7.51860': 51.692, 'FGBD01-4EN-1225120': 155.921223, 'FGBD01-3EN-1235100': 191.222, 'FGBJA1-S32S-SDUCR11': 148.18, 'FGBJA1-S40T-HTUNR16A': 107.33125, 'FGBD01-4EN-41560L': 38.4785, 'FGBD01-4EN-10.16100': 167.784, 'FGBD01-4EN-18.97100': 309.882, 'FGBD01-4EN-2575150': 863.55, 'FGBD01-4EN-D030-L050': 12.34623, 'FGBJ15-Z-S2S': 20.111667, 'FGBJ51-BT50-MEGA20D': 423.91875, 'FGBB01-M10X1.5-OH5': 286.81287, 'FGBB01-M8X1.25-OH5': 100.108468, 'FGBE-LPG': 0.80237, 'FGBA10-M3X90': 56.6604, 'FGBJ51-BT50XER20-150': 107.613334, 'FGBE10-16D-115L': 715.016, 'FGBA03-5.5X28X66': 140.9685, 'FGBD01-4EN-394575': 21.950225, 'FGBA03-17X130X220': 5.625, 'FGBD01-4EN-G104-084': 53.632, 'FGBD01-4EN-1R8D60L': 22.184, 'FGBC01-1/2X3/4-REX': 201, 'FGBD01-4EN-D11.1X120': 127.677051, 'FGBB01-M6X1.0-OH5': 75.802785, 'FGBDA2-LNGX120508ER': 14.904844, 'FGBA01-KTFS085': 403.2, 'FGBE07-D17X170L': 36.938, 'FGBJ15-Z-SB-3065TRP': 6.6128, 'FGBD04-LPGIL12-11-5': 107.478, 'FGBJ51-BT50XAK6-095': 70.06875, 'FGBJA10-25X25': 225.4, 'FGBE07-1655170': 27.892, 'FGBD01-4EN-D22050L': 9.732, 'FGBD01-4EN-6.620100': 125.192, 'FGBJ51-KM32NCMS32P': 387.24, 'FGBJ51-KM32TSMTFNL16': 116.91, 'FGBE-13.5': 78.8, 'FGBB01-5/16-32UNEF-2B': 128.536668, 'FGBB01-EUROPA-PT1/8': 13.9625, 'FGBD01-4EN-32DX150L': 320.34, 'FGBJ51-BT40XFMA31.75-45': 27.8, 'FGBD04-ECR500-O1': 57.288, 'FGBJ09-ECZR/L-40-5M': 175, 'FGBD04-ONET05T6ANER': 38.8266, 'FGBD04-SNET 13T6ANER': 39.735, 'FGBD04-SNGW1103R08': 74.746062, 'FGBD04-R/LG123H1-0200': 68.018, 'FGBHB602-SCM270': 650.468115, 'FGBJ51-BT40XFMB31754': 30.97, 'FGBJ51-BT40XBYB38-150': 250.172143, 'FGBD04-ECR400-O1': 41.544852, 'FGBA03-10.1X150': 5.808, 'FGBD01-4EN-D080-L060': 69.895625, 'FGBD01-4EN-1R8D1575L': 16.268, 'FGBJ51-SLC6-6': 18.501, 'FGBJ51-MY173ESC-R': 195.98, 'FGBJ51-M4XL150': 604.56, 'FGBA01-2.4X14X43XD2.4': 33.46, 'FGBJ11-BT50XLD32-105': 396.97, 'FGBJ10-MGNVR3125R-3': 32.5525, 'FGBD01-2EN-1R21050Y': 4.13, 'FGBJ15-Z-US3007-T09P': 2.873, 'FGBB01-M10X1.0-OH5': 132.413956, 'FGBE07-18X150L': 25.39, 'FGBJ11-BT50XFMB32-90': 133.16, 'FGBJ51-SLC12-11': 20.9625, 'FGBE11-35.08AF-AKCW': 205.8, 'FGBHB101-D77W10H50': 6231.4189, 'FGBA03-3X8X6DX60L': 42, 'FGBA03-9X13.5X10D82L': 154.736, 'FGBJ10-C5-17090-16W': 743.8, 'FGBJ10-CNMG120404N': 6.629866, 'FGBD01-4EN-D100-L070': 17.795384, 'FGBJ11-BT50XLC20-125': 96.136667, 'FGBB09-M10X1.0': 50.28, 'FGBJ51-42OD-21': 96.67, 'FGBD01-4EN-2R0.5X50Y': 11.444, 'FGBD01-4EN-1R10D75LY': 20.564, 'FGBJ51-NBC13-10AA': 43.9, 'FGBJA3-E8LSTLPR910AN': 148.628333, 'FGBD01-4EN-D15-75L-C': 126.364, 'FGBD01-4EN-45-60L-C': 126.364, 'FGBB01-M5X0.8-SPL': 399, 'FGBJ10-TF9058027R-06': 684.913334, 'FGBJ51-BT40XER32-125': 35.82, 'FGBD04-C5DTFNL17090': 744.8, 'FGBDA2-XDGT120308TR': 53.502, 'FGBD01-4EN-2R0.5L50': 5.381, 'FGBJ10-R220.48-0063': 500.922858, 'FGBD04-ONMU050410': 80.26453, 'FGBD01-4EN-8.1X10X47': 80.748, 'FGBD01-4EN-10.3X80L': 221.624388, 'FGBD01-2EN-D10R5L150': 155.92, 'FGBD04-V13JBR2525M': 279.8, 'FGBJ10-BT40XSBLC20': 65.183333, 'FGBJ10-SBT40XSBLC06': 57.31, 'FGBD04-TR-VB1304-F': 59.908816, 'FGBA03-32': 60.505, 'FGBJ10-D9.1X89LXS10': 175.605, 'FGBD01-4EN-10X10': 69.76, 'FGBA01-4X6X24': 29.648, 'FGBD01-4EN-25X30X32': 1866.705, 'FGBJ51-MY173ESBR21': 96.875, 'FGBA01-1.8X16X3': 80.643078, 'FGBJ15-Z-SBJM2.5': 0.8845, 'FGBJ10-TTFIR25-3T12': 196.42, 'FGBD04-V13JBR35060C': 943.36, 'FGBD04-SNGW1204R16': 62.756192, 'FGBD01-4EN-10R175L': 34.869, 'FGBD01-4EN-3X6X3': 40.91, 'FGBD04-WDXT042004G': 14.319, 'FGBD01-4EN-EL20-6.0': 64.3276, 'FGBD01-4EN-EL20-12.0': 147.186, 'FGBD01-4EN-8.1X10X22': 85.926666, 'FGBA03-3.7-HGS5': 433.853838, 'FGBJ15-Z-TS300L/HG': 4.2936, 'FGBB01-M10X1.0-GH7': 60.762, 'FGBJ10-XNMU060508-MT': 24.783, 'FGBY01-8.8X61X95': 27.212792, 'FGBJ10-C045X-SCLCR03': 260.47, 'FGBJ51-BT50SBLC12': 177.52, 'FGBD01-4EN-6X25X75': 84.807258, 'FGBA03-8.8X61X103-R': 63.41627, 'FGBA03-6.8X34X79-R': 48.67805, 'FGBA03-5.5X28X66L-R': 43.35751, 'FGBE07-10X38X133': 13.06, 'FGBA03-5X77L': 246.558, 'FGBJ11-D80-27-CN': 301.636, 'FGBHB201-PCDD7.5H8R': 938.13, 
        'FGBD01-4EN-D6XH20X75': 37.335, 'FGBJ51-SLC20-10MM': 24.668, 'FGBJ51-BT40XC32-090': 396.67, 'FGBJ51-BT40KG14100': 334.44, 'FGBJ10-BT40HSL8-120S': 294, 'FGBA03-4.9X150': 3.71, 'FGBJ11-C25-D38.8X130': 179.83, 'FGBD04-14.8XC20X125L': 179.16, 'FGBJ51-ER20-D1:6': 12.36, 'FGBJ10-BT40ER16-70': 30.412755, 'FGBJ51-CR12-12-80': 132.58, 'FGBJ15-Z-BT40-P40T': 31.905, 'FGBD01-4EN-R5.5X100L': 371.4975, 'FGBD01-4EN-D10R1L100': 37.504, 'FGBA03-4.1X100': 3.115, 'FGBJA2-SINR-1210-11': 30.89, 'FGBA03-8.0X150': 6.03, 'FGBJ51-ER32-060': 64.54, 'FGBJ51-ER32-160': 64.54, 'FGBHB201-TCD-D35XL80': 3553.689884, 'FGBE07-13.9X80L': 1521.84, 'FGBD01-8EN-D80X10X80': 1658.58, 'FGBJ51-SLC8-8MM': 20.9, 'FGBJ51-MY173ESCR25.5': 173.93, 'FGBD01-4EN-12X25X100': 325.288446, 'FGBB09-M10X1.5-100L': 26.81, 'FGBD01-4EN-15X75L': 176.246364, 'FGBD06-10XS10X80L': 144.345364, 'FGBD01-4EN-10R150H99': 35.762, 'FGBJ51-C25-10': 30.8925, 'FGBD01-3EN-D12X120': 37.203333, 'FGBBA301-M8X1.25': 23.905, 'FGBB02-M20X1.5': 31.87, 'FGBD01-4EN-D080L060R': 24.288, 'FGBD01-4EN-D110L075R': 32.404, 'FGBJ51-ER32-D14': 9.33, 'FGBJ10-TFM43OFS': 1260, 'FGBD04-OFCT05T3TN': 30, 'FGBB01-M22': 28.58, 'FGBJ51-BT40FMB22-100': 70.37, 'FGBJ51-ADS16-12MM': 66.5, 'FGBB16-M6X1-NRT': 48.801666, 'FGBA03-5.5X15X55': 35.196666, 'FGBB01-M10X1.5-OH5-R': 14, 'FGBD04-SIGER1010B-WH': 292.24, 'FGBJA60-CCMT060204MM': 18.544, 'FGBD04-TPMH080204MV': 8.308, 'FGBJ51-G3-M6': 25.63, 'FGBJ51-G3-M8': 25.63, 'FGBDA2-TPGT090204L': 9.6348, 'FGBA03-14-INOX': 6.79, 'FGBJ10-HSK-FMB32X100': 261.07, 'FGBJA60-CCMT060204': 21.582, 'FGBJA60-CNMG120404': 30.333, 'FGBD04-D15X150L-SC05': 131.888, 'FGBD04-TPGH080204LTT': 12.4836, 'FGBD01-4EN-16.5X10X60': 49.956, 'FGBJ10-HSK-SFC8-160': 226.675, 'FGBD04-13X12X12110': 125.9355, 'FGBJ51-02503367EM': 398.689, 'FGBB01-M12.7X2.0': 24.73, 'FGBB01-M10LYX1.5': 12.96, 'FGBJ10-39.8X45X20': 262.37, 'FGBD01-2EN-0.5R875': 12.484, 'FGBD01-2EN-0.25R0.5450L': 6.229, 'FGBD04-CCMT09T304F1': 15.438542, 'FGBJ51-03119894PS': 19.2755, 'FGBD01-4EN-12X90': 190.27384, 'FGBA03-9.1X10X89': 138.09, 'FGBD04-SNGW12045R12': 72.489756, 'FGBJ10-HSK-AD100SA': 1011.752, 'FGBJ10-BBT40CKB3-124': 232.253333, 'FGBJ51-OZ25-10HD': 4.235, 'FGBD07-68-D3R15D450L': 15.6, 'FGBA01-7XD8X13': 153.8316, 'FGBD04-D100X120L': 25.773333, 'FGBD01-D1040100L3F': 18.062, 'FGBD07-D8R1201004F': 15.46, 'FGBJ51-ER25-4MM': 11.85, 'FGBD04-D20X12-CC09': 109.87, 'FGBA03-2.5X6X60': 8.52, 'FGBE04-20X35X8': 2.442, 'FGBA01-D5.558X35XD6': 18.706784, 'FGBA03-7.0-HD': 4.926, 'FGBJ10-16IR-AG60-HD': 5.616, 'FGBDA2-TNMG160404-MA': 2.058333, 'FGBJ10-BT30-FMB27': 68.6, 'FGBDA2-VCMT08': 26.1181, 'FGBB09-M4X0.7-E': 51.154368, 'FGBD01-68-D38D450L': 12.134, 'FGBE14-3.175X15XHD': 12.859, 'FGBD04-GNDFR2525M-065': 220, 'FGBD04-GCMN4020': 38.427, 'FGBD01-4EN-D83080L8': 74.816216, 'FGBJ10-BT40-SHR6X90': 111.255, 'FGBE01-D15X40D16X100': 198.675895, 'FGBB01-T630M060X100': 129.249684, 'FGBD01-D2X8XD4X50L': 17.25, 'FGBJ51-SLC6-CO': 36.9785, 'FGBJ51-BT50SBL12-120': 94.92, 'FGBD01-11.4X30': 123.500764, 'FGBB03-M6X1.0': 4.5, 'FGBD04-DWLNR2525': 72.63, 'FGBJ10-HSK100AH': 322.81, 'FGBA03-7.6X8X79X114R': 9.635712, 'FGBD04-MFH17S1603': 110.23, 'FGBDA1-M3MIC6025': 11.315282, 'FGBD01-D20100200L4F': 136.81, 'FGBE01-D3X7.5X50': 11.84, 'FGBD04-PC-D12X45X150': 101.82, 'FGBA05-3X100X60': 16.224, 'FGBD04-SR0014H14': 191.41, 'FGBA03-3.455X23X66-R': 35.867114, 'FGBDA1-QT320': 5.962104, 'FGBD06-R2D450L': 2.572, 'FGBD04-C3DCLNL': 238.94, 'FGBE13-60X8.6X75-R': 8.462858, 'FGBA03-5.1X35X82L-RA': 10.07683, 'FGBA03-8.1X40D10X90R': 14.9924, 'FGBE07-D10.165XTL-R': 15.16, 'FGBD04-L10-JL-02': 88.08, 'FGBD01-68-D42075L': 11.07, 'FGBD01-68-D025D10': 29.722, 'FGBJ51-ER32ES-8': 16.347, 'FGBJ15-Z-DLS4-01': 4.811, 'FGBE07-10.1538130L-R': 10.9024, 'FGBD01-68-D61550L': 9.794, 'FGBE01-D11R0.5X8.1': 86.022446, 'FGBE01-D1640HD16100L': 99, 'FGBDA1-ECH300ECM100': 6.888, 'FGBE01-8.3X3.9X15': 100.804178, 'FGBDA1-MPT8330': 38.76923, 'FGBDA1-VBMT110304HQ': 9.677664, 'FGBD07-68-D6R0.51650': 9.95, 'FGBH36-21CZA201-HD': 2.072857, 'FGBJ10-BT30-C32-105': 71.755, 'FGBDA1-VBMT110304E': 5.986, 'FGBJ15-TNMG1603': 1.7885, 'FGBB01-M18X1.5HD': 10.3, 'FGBA05-3X90X100L': 29.738736, 'FGBJ15-STM1603-HD': 3.462, 'FGBD04-24X32X60': 162.6, 'FGBE01-D10R1X100L-R': 7.553333, 'FGBE01-D10R1X150L-R': 7.55, 'FGBDA1-CCGT06208': 5.494, 'FGBE01-D6X18H': 15.45, 'FGBA01-D8X114L': 6.816, 'FGBE01-6X20X60L': 41.72, 'FGBJ15W-VTW-50R': 16.72, 'FGBJA1-GFML2525': 92.37, 'FGBA01-6.2X8X34': 48.452, 'FGBA02-14X210': 2.18, 'FGBE07-10.15X40': 91.14, 'FGBD04-MCLNR2525-M12': 13.875, 'FGBE13-6X90X24': 30.14, 'FGBB01-M6X1X2.5': 14.71934, 'FGBA01-10.25X43': 86.406504, 'FGBE01-10X10X35': 68.663732, 'FGBB01-RH-29981': 71.3965, 'FGBJ10-BT50XSFCT6': 226.938333, 'FGBDA1-YCMU090716': 16.434434, 'FGBB01-M26X1.5': 34.9, 'FGBE01-D16XR5.5XH40': 78.235, 'FGBJ10-BT40AST0690': 88.33, 'FGBD01-D20X6HX2': 78.58, 'FGBDA2-APMT-1604PDER': 7.448766, 'FGBDA2-TPGX-160304': 21.249771, 'FGBDA2-TNMG-160N': 2.949065, 'FGBD01-4EN-G105-086': 62.275, 'FGBA10-10.0X90': 39.95132, 'FGBDA2-TPKN-1603PDTR': 8.38852, 'FGBD01-4EN-D200-L100': 193.9172, 'FGBE07-G706-100': 267.84, 'FGBD01-4EN-G104-130': 330.971068, 'FGBA03-1.5': 1.820434, 'FGBD01-4EN-D090-L100': 86.5938, 'FGBB09-M4X0.7': 32.895168, 'FGBA02-10X160': 1.52, 'FGBC01-M4X0.7': 9.379188, 'FGBC01-M10X1.5': 10.272444, 'FGBDA2-SEDT1204AFTN': 6.552, 'FGBJ51-SLC06-06': 38.028, 'FGBJ51-ER32-8': 12.74, 'FGBJ51-ER32-20': 5.128, 'FGBE07-D1038601336T': 14.231472, 'FGBD01-4EN-D1320460': 18.696, 'FGBA05-2.5X60': 7.676763, 'FGBA03-5': 3.286, 'FGBDA2-WNMG-080408B': 1.612145, 'FGBJA2-SIR-2016-16': 31.0374, 'FGBJ15-Z-MS630': 1.349818, 'FGBL14-AA-20X8X6': 54.91992, 'FGBJ15-Z-SMW422': 6.276, 'FGBJ10-BT40XBYB48150': 301.542101, 'FGBD01-2ED-10.675130': 108.084, 'FGBJ09-2TXD13X28X90': 178.60326, 'FGBA02-5': 0.3822, 'FGBJA6-01-E12-050': 90.796292, 'FGBD01-4EN-D62050L': 10.92895, 'FGBA02-6': 1.191, 'FGBA02-15': 2.035647, 'FGBJ09-2TXD19X169L': 681.720176, 'FGBJ10-BT40XSBL6-130': 94.5, 'FGBD01-4EN-D25450L': 18.410588, 'FGBDA4-3HER19WVKX': 22.626, 'FGBJA1-S25RMTUNR16': 42.613643, 'FGBA03-24X85X145': 71.760577, 'FGBD04-VPGT110302CF': 25.143, 'FGBJA1-C10M-STUPR11': 86.06, 'FGBD04-DNMG150404GU': 8.6428, 'FGBJA1-A25MHFIR75100': 212.395, 'FGBJ51-ER16-7': 10.089, 'FGBJ51-ER16-8': 15.537, 'FGBD04-TCMT090204UM': 17.277, 'FGBJA1-S40T-PDUNR15': 153.33318, 'FGBH36-3D-D': 407.73, 'FGBJ51-ER20-12': 4.688, 'FGBJA6-KGBAR2525M-16': 144.807041, 'FGBJ50-SH0416-100': 40.556841, 'FGBJA3-SVNR2525M-12N': 52.761613, 'FGBDA4-3ER1.25ISOVKX': 22.62, 'FGBDA4-3ER1.75ISOVKX': 15.08, 'FGBE07-D258': 8.199294, 'FGBJA2-SINR-1616S-16': 68.811512, 'FGBJ15-Z-ER16A': 15.702, 'FGBD01-4EN-10DX150L': 39.966667, 'FGBD04-VBMT160404HQ': 10.42948, 'FGBJ51-KS-13.3X42L': 90.698744, 'FGBJ51-KS-16.9X50L': 104.482102, 'FGBJ51-ER32-15': 5.204, 'FGBJ10-BT40XER32-150': 40.63125, 'FGBJ51-26.3X15.5': 90.658392, 'FGBJA3-XKGBL-2525M22': 133.954566, 'FGBJ51-ER40-13': 10.098313, 'FGBD01-4EN-D5.21550L': 55.578567, 'FGBA03-4.8': 4.810461, 'FGBA03-14.1': 57.693, 'FGBD04-GBA43R200-010': 34.267443, 'FGBH36-CSR-10S': 22.77, 'FGBD01-D6.83060L': 30.16776, 'FGBD01-4EN-D6.83375L': 85.488884, 'FGBH35-8': 2.1275, 'FGBJ10-BT50XFS40F-75': 120.84604, 'FGBD01-4EN-D8.32375L': 28.447778, 'FGBA03-18.6': 25.66, 'FGBJ15-Z-SMC-432': 6.479006, 'FGBJ10-BT30A31.75-45': 33.538225, 'FGBA03-15.8': 28.150164, 'FGBD01-4EN-4DX100L': 12.334812, 'FGBB01-M14X2': 14.611276, 'FGBD01-4EN-D8.054060': 65.683995, 'FGBJ15-Z-CP50-21': 2.32323, 'FGBDA4-16ERAG55': 8.12, 'FGBDA2-LNGX120504ER': 21.447501, 'FGBA03-2.6': 3.6594, 'FGBD01-4EN-5.124080': 67.077, 'FGBJ11-C16-CBR20': 89.284074, 'FGBJ50-NC16-08': 14.053568, 'FGBE14-4.2X9.4X6X44': 25.832215, 'FGBB01-M4X0.7': 15.41526, 'FGBJ15-Z-LS-2N': 7.205237, 'FGBJA3-SNR0032S16': 65.81835, 'FGBJ15-Z-SCR-W1/4': 3.510312, 'FGBDA4-16ERG60-BMS': 6.6635, 'FGBJ11-AQXR252-S25': 55.287414, 'FGBD04-CCGT060204UM': 12.534885, 'FGBDA2-SNHQ120508R': 109.152, 'FGBJ10-BT40XFMB27-90': 34.92, 'FGBJA3-MVJNL3232P-16': 78.98202, 'FGBJ15-Z-WN08-4': 5.265468, 'FGBJ12-SMB25SCK2-135': 100.92147, 'FGBJA1-EBSB25-C12': 68.012295, 'FGBJ09-TB34-S25-160': 59.236515, 'FGBJ15-Z-LL-3N': 7.240019, 'FGBJ51-SSC32-25': 15.078, 'FGBJ10-BT40XSBL6-100': 55.97, 'FGBJA1-C12Q-SDQCR07': 309.179505, 'FGBDA2-SCMW09T304-3R': 33.347964, 'FGBJ11-SE80-6': 63.6244, 'FGBJA1-C12MSCLCR0618': 141.145492, 'FGBD04-DCMT11T308': 11.920568, 'FGBE07-D9.2X61X130': 89.0742, 'FGBE07-D13.5X77X124': 167.6174, 'FGBDA2-SDMT120508SR': 28.82798, 'FGBJ51-BT50XBYB22-150': 292.85, 
        'FGBD01-2EN-816100': 41.687826, 'FGBD01-4EN-10.21275': 64.995748, 'FGBD01-2EN-1020150': 79.653334, 'FGBD01-2EN-61275': 22.992, 'FGBE07-D14811638T': 40.697654, 'FGBA03-3.1': 1.046, 'FGBD04-LOMU100408ERG': 37.94235, 'FGBD04-VCMT160404HQ': 21.330936, 'FGBJ51-SKS16-8': 26.896522, 'FGBJ51-SKS16-10': 25.805, 'FGBD01-4EN-D813.567': 38.1, 'FGBD01-4EN-D1624100': 99.930923, 'FGBB01-M8X1.25-6HX': 154.144, 'FGBH36-WH-P1C': 38.295, 'FGBD01-2EN-1.5R35205': 15.46, 'FGBD01-4EN-41275L': 55.829442, 'FGBJA3-TMGEH2525-2': 64.547342, 'FGBB09-M6-ISO2/6H': 168.65324, 'FGBJ10-BT50XSBL12100': 94.915, 'FGBD01-4EN-0.2R3D75': 95.703884, 'FGBB09-M6X1.0-OH5': 60.79647, 'FGBD01-4EN-1R10D150L': 95.024, 'FGBD01-4EN-D616X100L': 98, 'FGBD01-4EN-51360': 57.8856, 'FGBD06-R5X25DX150L': 690.824, 'FGBD06-R5X10DX100L': 117.396, 'FGBD01-4EN-1030100L': 50.36353, 'FGBD06-R5X10DX75L': 39.793333, 'FGBD01-2EN-1R242050': 13.273333, 'FGBD01-4EN-1R41350': 16.90867, 'FGBD01-4EN-1R3C50L': 10.991, 'FGBD01-4EN-2R5C50L': 13.922, 'FGBJ51-BT50SBL12-170': 170.69, 'FGBE07-D12.092251504': 228.924, 'FGBD04-VNMG160408MS': 5.4124, 'FGBD01-4EN-12.425100': 245.586516, 'FGBD01-4EN-6.610100': 212.385649, 'FGBE07-D7.2235754T': 139.035876, 'FGBD01-4EN-13.021575': 177.498, 'FGBA03-3.8X24X66': 69.587931, 'FGBJ12-R429UA12EDC32': 234.37, 'FGBJ12-EB18N': 44.55, 'FGBJ51-PJC20-9': 74.955, 'FGBBC13-BL5': 116.388632, 'FGBJ51-BT50XER40-150': 56.06, 'FGBE10-16D-100L': 642.834, 'FGBE10-16D-105L': 280.778, 'FGBD01-4EN-61560': 14.938, 'FGBA03-11.1': 14.664, 'FGBDA2-SPMG-050204': 22.80696, 'FGBJ51-SKS10-6': 17.45, 'FGBD01-4EN-7.675100': 221.4849, 'FGBA03-5.9': 2.133, 'FGBB01-PS3/8-19': 107.31, 'FGBEE11-15X90': 28.631212, 'FGBD01-4EN-645100': 40.6924, 'FGBD01-4EN-2R4D75L': 18.534, 'FGBD01-4EN-0.52650': 18.532, 'FGBB01-PS1/8-28': 56.90175, 'FGBDA2-SNMG-090412MK': 14.7912, 'FGBD01-5EN-22816200': 38.705, 'FGBD04-LG123L1-0200': 181.28, 'FGBD01-2EN-D11050L': 14.92, 'FGBD01-4EN-D21050L': 9.732, 'FGBD01-4EN-1R6D50L': 9.06, 'FGBA03-5.5X66': 38.9, 'FGBD01-4EN-11.660105': 220.486152, 'FGBJ15-Z-54511-T15P': 5.079, 'FGBD04-LPGIL12-8.5': 29.49, 'FGBD01-4EN-D10R370L': 101.43, 'FGBD04-SP300PC9030': 3.002, 'FGBD01-4EN-0R8D75L': 56.274, 'FGBJ51-BT40XER40-80': 33.4825, 'FGBJ15-Z-CS80AJET': 3.169, 'FGBD01-4EN-D128250\n': 205.204425, 'FGBD04-CCMT060208GK': 24.773, 'FGBA03-4.3X24X66': 26.672, 'FGBJ09-LF123H25-2525BM': 174.3, 'FGBJ51-BT50SRK 10X100': 459.61, 'FGBD01-S-HB-HP214': 305.533332, 'FGBD01-F0010HA3HP213': 567.5, 'FGBD01-4EN-D060-L075': 18.3768, 'FGBD01-4EN-0.5R10D10': 140.59, 'FGBB01-M8X1.25-RN': 4.115, 'FGBB09-SP-OX-M6X1.0': 11.752, 'FGBJ51-BT40XGSK16165': 69.77, 'FGBJ15-Z-D-T07P/T09P': 5.752, 'FGBJ51-BT50MLD32-105': 408.71, 'FGBJ51-BT50XER32-150': 146.54, 'FGBD01-4EN-31550LY': 7.812, 'FGBD01-4EN1.5R35205Y': 8.248, 'FGBD04-CCMT060208NSU': 4.334666, 'FGBD04-DP-PR1535': 13.753566, 'FGBJ11-BT50XER40-80': 107.64, 'FGBJ11-BT50XER40-100': 114.35, 'FGBHA301-EXSUS-POT': 42, 'FGBJ51-SLC20-12MM': 46.744, 'FGBJ51-SLC20-16MM': 27.084, 'FGBJ10-BT50SRK10X100': 230.104, 'FGBD04-3E-1.5RUL9': 24.274, 'FGBD01-4EN-4D50LY': 5.564444, 'FGBJ11-BT50XMB22-105': 74.9775, 'FGBD01-2EN-1R3D50Y': 5.381, 'FGBJ10-6NTE90-225-25': 45.648, 'FGBJ10-VCMT080202VF': 12.4725, 'FGBJ10-WDX155D3S20': 395.472, 'FGBD01-4EN-D090-L070': 17.795384, 'FGBB09-M10X1.0-OH5': 103.577454, 'FGBJ11-BT50XR16A-150': 57.173333, 'FGBJ51-BT50-DC12-120': 100.07, 'FGBJ51-BT50SKS16-165': 129.25, 'FGBJ51-MEGA20D-105': 77.16, 'FGBDA2-D3X1.5X50L': 5.572, 'FGBD01-4EN-6R1X50LY': 13.689, 'FGBJ11-GTIR3ES40A20': 172.875, 'FGBD01-4EN-100X75LY': 19.425, 'FGBD01-2EN-1035100Y': 25, 'FGBJ11-D63-22-SN': 756.95, 'FGBJ10-BT40XFMA32': 57.7275, 'FGBJA3-S12MSVJCR816A': 78.423333, 'FGBJ51-BT50ADS12-170': 153.61, 'FGBJ51-BT50XER16-150': 55.29, 'FGBJ10-1612-65': 26.5175, 'FGBJ10-A12M-16AE': 147.13, 'FGBJ11-BT40FMB22-150': 80.3, 'FGBD03-SLOT033-04': 25.656, 'FGBD01-6END40W16SL33': 509.44, 'FGBJ10-TDT2E-1.0RU': 31.215, 'FGBJ10-3PKT100408R-M': 21.95019, 'FGBD04-050050HP-015F': 37.13, 'FGBA03-18': 22.22, 'FGBJ10-MO080R-ALC23': 519.12, 'FGBD04-TPKN-1603PPSR': 21, 'FGBD04-N123T3-0100': 111.012, 'FGBJ10-6NTE90-332W32': 331.406, 'FGBD01-4EN-10X10X20': 54.960486, 'FGBJ10-CBH-2522-210': 130.78, 'FGBDA2-AOGT-123604': 8.626733, 'FGBD01-4EN-10X20X75': 76.384, 'FGBH70-S4X35MM': 687.275, 'FGBJ50-A2101013': 108.79, 'FGBJ10-D9.4X89LXS10': 117.07, 'FGBF02-H41SD': 276.34, 'FGBD01-4EN-1RX7.0': 67.1031, 'FGBD04-10X25X100': 170.24, 'FGBDA2-5.5R11': 88.36, 'FGBD01-2EN-D10X60': 78.48, 'FGBD01-4EN-D11X85': 95.92, 'FGBD04-VCMT080204': 20.946387, 'FGBD01-4EN-3X6X4.5': 74.544, 'FGBE10-39.9X25X125L': 318.888, 'FGBD01-4EN-EL20-8.0': 62.229, 'FGBJ10-SDJCR1616JX': 71.455, 'FGBJ11-D125-40-SN': 865.08, 'FGBD01-4EN-16DX75L': 44.648, 'FGBJ10-105LXS16-6F': 341.865, 'FGBY02-4EN-D100-L070': 26.830655, 'FGBJ51-NBC20-20AA': 48.43, 'FGBD04-EZH04525.0HP': 317.16, 'FGBJ11-NT40XNBH2084': 682.16, 'FGBJ12-SBJX2016-68': 53.78, 'FGBA03-3.8X24X66L-R': 43.549744, 'FGBD01-3EN-H50XL100': 373.34, 'FGBE07-4X40X85': 6.608, 'FGBE07-20X60X195': 26.598, 'FGBJ11-BT40FMB40-45': 86.215, 'FGBD01-2EN-10R5-150L': 49.016, 'FGBD01-2EN-D20X100L': 124.44, 'FGBD01-4EN-16DX100L': 214.665, 'FGBJ10-BT40SBL25-100': 108.5175, 'FGBJ10-BT40HSL08-90M': 266, 'FGBJ10-BT40ER16100IL': 105, 'FGBA03-12.1X250': 19.63, 'FGBJ11-C25-D39X130L': 226.98, 'FGBJ51-SLC12-8MM': 38.618, 'FGBZ02-K551125': 389.673333, 'FGBD04-CNMG120408EM': 11.9049, 'FGBJ51-BT30FMB22-60': 48.14, 'FGBJ51-MY171ESBS16.7': 104.1675, 'FGBD04-VNMG160404SG': 15.033, 'FGBD04-TPGH080204L': 13.464118, 'FGBD01-2EN-3R1.5X15': 13.082, 'FGBD01-3EN-D20X150': 88.594, 'FGBJ11-BT40XLBK2-85L': 28.723, 'FGBJ51-EWN25-47': 238.621, 'FGBJ51-BT30XER32-70': 31.352, 'FGBJ51-BT30-A227-090': 133.04, 'FGBJ51-ER25-100': 58.6, 'FGBJ51-ER25-160': 58.6, 'FGBD01-4EN-D90L75D9': 73.3675, 'FGBJ10-MS75TX27': 94.36, 'FGBD04-15.0XC20X125L': 105.82, 'FGBE07-7.1X25X70L': 844.29, 'FGBD01-4EN-6X6X75': 22.646, 'FGBJ51-SLC12-4': 19.31, 'FGBJA1-SCLCR06-R': 245.89, 'FGBD01-2EN-D16X100': 51.04, 'FGBA01-4.05X22X6R': 23.9, 'FGBA03-11.8X55X102R': 28.358944, 'FGBD01-4EN-16X42X100': 472.209801, 'FGBA03-1-10': 43.355, 'FGBD01-4EN-D52050R': 13.94436, 'FGBD01-4EN-8X50X100R': 20.752472, 'FGBD04-K5D20025-07': 340.96, 'FGBD01-4EN-6.920100R': 13.95, 'FGBJ51-ER32-D12': 9.33, 'FGBD04-XPMT06X308P': 32.601429, 'FGBJ10-HSK-SFC12-160': 226.675, 'FGBJ10-HSK-ASR08L105': 1119.195, 'FGBJ10-HSK-ADS06L130': 549.89, 'FGBJ10-HSK-ADS16L130': 528.89, 'FGBJ51-ADS12-10MM': 57.166666, 'FGBJA60-CCMT060204MF': 18.544, 'FGBD04-EPNW0603TN-JP': 5.0616, 'FGBD01-3EN-D11.15X12': 370.730452, 'FGBJ51-26698A': 130.406, 'FGBD04-CCGT060204MFP': 15, 'FGBD01-2EN-1.5R3450L': 6.229, 'FGBD01-2EN-2R4475': 4.305, 'FGBD01-2EN-1R675L': 12.285, 'FGBD01-2EN-1R875L': 12.2775, 'FGBD01-2EN-1R8100': 16.358, 'FGBD01-2EN-1R1075L': 23.6685, 'FGBB09-M6X1.0-HD': 9.12, 'FGBD04-CCMT09T308E': 12.567648, 'FGBD01-4EN-11X12X100': 148.372, 'FGBB09-M20X1.5': 308.553504, 'FGBA01-3.8-ACF75': 268.632, 'FGBJ15-Z-030310': 3.17174, 'FGBDA2-LOGU030310DH': 25.686908, 'FGBD04-MFH25S2503': 125.284444, 'FGBD04-C20-FMB22': 15.02, 'FGBJ51-BT50XC32-105L': 245.3725, 'FGBD01-2EN-25.5X60': 232.507143, 'FGBJ51-DC12-12': 12.914, 'FGBJ10-4NTF90863': 373.71, 'FGBD01-4EN-1R62075L': 11.008, 'FGBD07-D10R125D1075L': 16.216, 'FGBD07-D8R12575L': 11.904, 'FGBD06-D1R0.550L': 3.387, 'FGBD01-D82575L': 9.764, 'FGBD04-MFH32-S32-03': 82.403333, 'FGBD01-4EN-1R8X70': 73.797, 'FGBA03-8X41X79X8': 174.534, 'FGBJ10-TF63': 60.1375, 'FGBJ10-14.8X50X20': 150.44, 'FGBD06-68-R350L2F': 7.323, 'FGBD01-D620754F': 7.082, 'FGBD01-D61550L3F': 9.858, 'FGBD07-D1R0.53D450L': 4.882, 'FGBA01-16-HD': 22.62, 'FGBA03-4.2-HD': 1.642, 'FGBA03-8.6-HD': 4.066667, 'FGBJ10-RPMT1204MO-HD': 4.7678, 'FGBD04-4NHT060310R': 53.690356, 'FGBD01-4EN-K-4ENL': 84.152541, 'FGBDA2-GDM3020N': 34.119999, 'FGBD06-D63XD8': 213.12, 'FGBJ10-BT40-25': 118.56, 'FGBD04-D40.2X80L-C20': 158.924615, 'FGBD04-D208100L-WC04': 105.295, 'FGBD07-D3R11050L4F': 4.088, 'FGBD01-68-D1X5XD4': 6.224, 'FGBA03-9.5-HD': 4.873333, 'FGBD01-D4X8XD4X75L': 11.017, 'FGBJ10-QI-LAFG12C25': 335.97, 'FGBD04-S10K-SCLCL06': 9.355, 'FGBD07-D1030D1075L': 17.146, 'FGBDA2-VNMG160408': 2.7038, 'FGBDA2-TNMG160408': 1.9901, 'FGBD01-D4X20XD4X50L': 6.218, 'FGBJ15-Z-WT08': 1.432, 'FGBD04-M4.0X10X60': 9.357778, 'FGBDA1-SSAQM30': 16.28106, 'FGBJ51-C20-APU13': 35.19, 'FGBJ15-Z-ET16-HD': 2.79, 'FGBD01-D48D475L4F': 3.983333, 'FGBD01-D8R125120L4F': 26.61, 'FGBDA1-GU-AC520U': 8.353852, 'FGBE01-4FD8R130D8': 90.0135, 'FGBD06-R0.5D450L': 2.572, 'FGBDA1-MB09G2000214R': 53.28, 'FGBD01-D4R0.5X10': 8.154, 'FGBJ51-DC08-120-HD': 66.44, 'FGBD04-TL100XSD32': 615.38, 'FGBDA1-TPGH090204-1N': 25.52, 'FGBE01-16R5.5X32-R': 39.881192, 'FGBDA1-NF2T6310': 9.794, 'FGBDA1-SMT8430': 12.3812, 'FGBDA1-TNGX160616SR': 26.816, 'FGBDA1-CCMT060204GK': 7.095, 'FGBA03-6.8X34X8D-R': 9.853, 'FGBA03-DMC5.55D44L': 10.467486, 'FGBD06-R425D875L2F': 13.716, 'FGBB01-M16X1.0': 17.405, 'FGBA03-10X40X10X90': 184.5, 'FGBD01-12X25X100-R': 10.660062, 'FGBD06-68-R325D6': 29.456, 'FGBDA1-SNGX1204': 32.605, 'FGBDA1-UDD9335': 12.5785, 'FGBJ51-FH010': 276.765, 'FGBD04-DVPNR2020K': 83.4, 'FGBE01-D1230HD1275L': 84, 'FGBE01-D15XR1X50L-R': 34.63, 'FGBDA1-LCMF031304': 38.158552, 'FGBD04-D57.95-CC0908': 194.38, 'FGBD04-DWLNR2020K06': 103.39, 'FGBD04-805D1995S25C': 208.6, 'FGBE07-6X48X93XHD': 5.17, 'FGBB01-M4X0.7P2': 21.631, 'FGBE07-10X38X133XHD': 6.73, 'FGBD07-D420D475L': 9.524, 'FGBD07-D62075L': 6.5432, 'FGBDA2-CNMG1204': 8.699535, 'FGBD04-A12M-SVJCR08': 305.8387, 'FGBB09-M4X0.7Z': 26.2404, 'FGBD07-D6R140150L': 23.71, 'FGBA03-D5.1X6.2X25': 158.323686, 'FGBD04-D25-12': 14.474, 'FGBE07-6.06X6.1-R': 10.425822, 'FGBDA1-XNMX0605': 41.954955, 'FGBDA2-WNMX060308': 25.501428, 'FGBB09-M16X1,.5HSSE': 81.276, 'FGBJ11-D32X150': 196.5, 'FGBJ11-D13.92X10.4': 311.04, 'FGBJ10-BT40FMB22-150': 75.7175, 'FGBE01-D10R0X100L-R': 7.44, 'FGBE01-D8R1X50L-R': 6.22, 'FGBE01-D9X25X75L': 36.9, 'FGBDA2-DMX11T310SR': 17.716698, 'FGBD04-D44X150L': 164.31, 'FGBDA2-LCMF04D13MO': 43.3596, 'FGBE01-D6R0X75LX4F-R': 3.453333, 'FGBE01-D8R1X75L-R': 6.316667, 'FGBJ51-BT40SBL8100HD': 122.9, 'FGBB01-E61M8TXC': 45.884, 'FGBA01-D5.1X6.3': 162.590001, 'FGBDA1-LBMT0603R': 11.888, 'FGBA01-D9X124L': 8.956, 'FGBE01-10X25X70LX10': 70.95, 'FGBE01-D4.05X10XR0.3': 51.53824, 'FGBA01-9.0X15X8X12.0': 100.4175, 'FGBJ15-Z-M2X0.4': 1.27, 'FGBJA1-32A3R033': 396.98, 'FGBA03-D2R1X4.5H': 12.77, 'FGBA01-9.2X39X93X10': 55.346666, 'FGBJA1-EMRW-C20': 31.72, 'FGBB01-A-POT5P': 71.92, 'FGBE01-5R0.5': 35.68, 'FGBB01-A-SFT2.5P': 84.84, 'FGBDA2-SNMG-120408N': 19.40682, 'FGBD01-4EN-D100-L075': 77.36834, 'FGBB09-M8X1.25': 19.2, 'FGBB01-M10X1.5': 67.3013, 'FGBDA2-HNPJ-0604ANSN': 26.934, 'FGBD01-4EN-G104-1209': 161.065708, 'FGBD01-2EN-1380ACZ50': 285.225, 'FGBH35-1.5-13MM': 12.62, 'FGBA02-16': 4.8906, 'FGBA03-8.7': 7.796, 'FGBEE11-40X90': 61.143, 'FGBD04-PC9030': 14.274882, 'FGBD06-R0.5X8X50L': 8.765018, 'FGBD07-4ENR0.52D550L': 9.679577, 'FGBA02-16X160': 2.38, 'FGBB03-M5X0.8': 0.434584, 'FGBD04-WCFN3A-AC225': 4.530893, 'FGBD01-2EN20.2100150': 557.749752, 'FGBD01-4EN-D62075L': 12.53, 'FGBD06-R3126D75L': 23.18, 'FGBD06-R1.564D50L': 13.15788, 'FGBJA6-MGEHR2525M-2': 60.54, 'FGBJ10-BT40-ER16-100': 47.766667, 'FGBJ51-ER32-7': 7.576, 'FGBJ15-Z-BT40-45': 11.159, 'FGBJ51-SLC12-08': 18.09, 'FGBB01-M6X1.0': 66.796114, 'FGBJ10-BT40XETP16120': 112.482762, 'FGBJ10-BT40XSBL12-70': 74.288, 'FGBDA3-16IR140W-S': 10.658616, 'FGBE07-D62640936T': 28.20426, 'FGBJ15-Z-GXE16': 5.306501, 'FGBA03-7.5': 5.789, 'FGBJ15-Z-01': 3.529, 'FGBD01-4EN-D1X3X50L': 17.933334, 'FGBD01-2ED-12.145100': 131.73, 'FGBA03-17.5': 28.684, 'FGBD07-4ENR110D100L': 113.04, 'FGBB09-M5X0.8': 18.129, 'FGBDA4-16ER1.00ISO': 30.192, 'FGBJ15-Z-M6.3X13.2': 4.194243, 'FGBD04-CCMT09T308': 12.204648, 'FGBD04-DCMT11T304-MV': 21.528528, 'FGBJA3-SCLCR-2525M09': 700000, 'FGBA03-8': 9.92742, 'FGBA02-7': 0.4135, 'FGBJ15-Z-MS625': 1.33452, 'FGBD01-4EN-D310450L': 18.7, 'FGBD01-4EN-D4244100L': 9.186093, 'FGBDA3-3IR19WFTVKX': 22.626, 'FGBJA1-S32RMTUNR16': 81.986585, 'FGBA03-3.15X18X50': 7.895451, 'FGBD06-R2X4DX50L': 14.13, 'FGBA03-4.4': 3.906045, 'FGBE07-D545554876T': 8.109928, 'FGBDA3-3HIR14WVKX': 6.333406, 'FGBJA1-SCLCR06-12': 88.8888, 'FGBD01-4EN-D5.514650': 8.908612, 'FGBDA4-3IR1.25ISOVKX': 19.006, 'FGBD07-4ENR14D50L': 7.048464, 'FGBD04-DNMG150408TK': 7.5719, 'FGBJ52-ME-420': 17.28, 'FGBJ10-BT40XFMB32-45': 56.5725, 'FGBJ15-Z-WP-1S': 1.948223, 'FGBJ51-A-25MM': 30.909879, 'FGBJ52-C16XER16A-50': 24.754665, 'FGBJA1-SIGER2525-EH': 266.88, 'FGBF02-17X280': 4.068, 'FGBD04-DNMG150402PP': 14.028, 'FGBD01-4EN-D1675150L': 466.84086, 'FGBJ10-BT30-APU13-10': 49.15108, 'FGBJ10-BT30-ER25-60': 29.04382, 'FGBJA1-S16Q-SVQBR11': 20.408176, 'FGBJA1-S25R-SDUCR11': 70.48, 'FGBJA3-GFVR2525M201A': 76.228857, 'FGBD04-VCMT080204VF': 21.5576, 'FGBJA3-MTQNR2525M16': 83.24, 'FGBJA1-A1505252-5MM': 194.602889, 'FGDB04-VBMT110304HQ': 14.707076, 'FGBA03-5X62X92': 1.206436, 'FGBJ10-BT30-ER16A120': 41.108176, 'FGBJA6-SGTHR2020-3': 38.739988, 'FGBJ51-ER40-14': 10.098313, 'FGBJ51-35.7X17.5': 104.226012, 'FGBJ51-ER40-10': 17.401428, 'FGBJ51-ER40-11': 10.098313, 'FGBJ51-ER40-12': 8.5775, 'FGBD01-4EN-D1955100L': 159.2987, 'FGBJ10-BT40XER40-150': 49.687274, 'FGBJ51-ER40-23': 9.39, 'FGBE07-D8.18.57': 190.535025, 'FGBJ50-SH0716-100': 35.983108, 'FGBDA3-3HIRG55VKX': 22.788, 'FGBA03-8.9': 12.840693, 'FGBJ10-BT50XFMB40-50': 92.84, 'FGBJ51-BT50XER32-200': 127.41643, 'FGBD01-4EN-2050150L': 253.911334, 'FGBJ10-BT30XSCK6-60': 79.069778, 'FGBD01-4EN-20D-150L': 179.5, 'FGBJ10-BT40BSA72-180': 77.435292, 'FGBJ51-BT50XMLD32105': 255.268102, 'FGBJ15-Z-BT50-45': 30.770871, 'FGBB01-M16X2': 16.505, 'FGBD01-4EN-D4.054075': 82.618629, 'FGBJ15-Z-CS70-20': 1.1775, 'FGBJA6-01-A211100100': 622.484235, 'FGBJ15-Z-CPS-5R': 4.348399, 'FGBD01-4EN-9.232080': 109.164, 'FGBA03-2': 0.9163, 'FGBB01-M5X0.8': 12.511244, 'FGBJ15-Z-CS35115': 1.258, 'FGBJ15W-ISO-30': 17.54384, 'FGBDA4-16ER11BSPT-TF': 10.50945, 'FGBJ09-AXO1632-123A': 69.237496, 'FGBJ15-Z-SCR-W3/8': 3.949101, 
        'FGBJA1-S20R-MWLNR08': 73.37, 'FGBJ15-Z-PC-2': 2.781922, 'FGBJA1-S25-DRV190M': 282.643333, 'FGBDA2-SCMT-060210': 18.11844, 'FGBJ15-Z-LT-2': 3.505924, 'FGBJ15-Z-CS22': 0.877578, 'FGBDA2-SNHQ1203H': 13.16367, 'FGBD01-6EN-301016120': 39.59523, 'FGBE07-D9.2D10.33': 84.36, 'FGBJA1-SBJ-1610-40L': 48.705579, 'FGBJA1-SBJ-1612-53L': 32.4325, 'FGBJA1-C10MSCLCR0615': 79.29522, 'FGBJ15-Z-GR-6R': 1.755156, 'FGBJ09-CT15-60-25-160': 342.2554, 'FGBD01-4EN-2550L': 4.158, 'FGBJ12-ST08-M5-100': 40.344782, 'FGBD01-4EN-D252550L': 9.011662, 'FGBD01-4EN-D1X3X60': 21.54, 'FGBD01-2EN-41075': 9.406067, 'FGBD01-4EN-D12.45251': 204.198, 'FGBA05-30X60': 34.24, 'FGBD01-4EN-D090-L150': 126.3729, 'FGBA03-15.8X140': 17.228429, 'FGBJ51-SKS16-12': 50.792, 'FGBD01-2EN-2560L': 10.357, 'FGBJ51-SLC12-12': 18.09, 'FGBJ51-BT50XSBL12-10': 124.463, 'FGBD01-2EN-612100': 14.15625, 'FGBD01-2EN-82575': 41.565, 'FGBD01-2EN-1020100': 38.055416, 'FGBD01-2EN-102075': 24.813011, 'FGBJ51-BT50XER25-70': 75.366025, 'FGBD01-4EN-10DX50L': 49.028, 'FGBD01-4EN-1R10D50L': 49.028, 'FGBD01-4EN-61875': 25.903182, 'FGBJ51-SLC12-05': 18.09, 'FGBDA2-WNMG-080408E': 21.380045, 'FGBJ51-BT50XSKS16-16': 250.861666, 'FGBJ51-SKS16-16': 21.8025, 'FGBDA2-SEKT1204AFN': 10.07001, 'FGBD01-4EN-3.022575': 18.62, 'FGBJA3-ETJNR-2020K16': 43.505, 'FGBJA6-EGEHR-25B': 51.487011, 'FGBDA4-16ER14BSPT': 15.735, 'FGBJ51-SKS16-04': 
        6.4375, 'FGBD04-TCMT090202MF': 26.03, 'FGBD01-2EN-1035100': 150.128, 'FGBD01-4EN-20D-200L': 258.676, 'FGBB09-M4X1.0': 1.295, 'FGBE07-6': 111.975665, 'FGBD01-2ED-10.63575': 88.128, 'FGBE07-10.15': 479.35704, 'FGBJ51-ER160H-08': 29.26, 'FGBA03-11.4X55CX102L': 128.78, 'FGBD01-4EN-10.625150': 192.731904, 'FGBD01-4EN-3.8X30X75': 51.371133, 'FGBJ51-ER16-03': 10.46, 'FGBJ51-PJC20-12': 79.6275, 'FGBDA2-CCGT060202': 19.9998, 'FGBJ12-BJ1620-083': 32.395, 'FGBJ15-Z-BT40-45-XT': 9.28, 'FGBA03-8.8X61X103': 360.361, 'FGBA03-6.8X34X79': 228.47406, 'FGBJ10-BT40-210': 33.866667, 'FGBD01-2EN-101575': 52.5, 'FGBJ51-SKS10-8': 17.45, 'FGBDA2-TNMG-130404MK': 9.3915, 'FGBD01-4EN-7.53575': 129.42, 'FGBJ12-FDC-80X08B22': 206.97, 'FGBJ09-RX123L25': 395.08, 'FGBA03-11.6X71X118': 308.473542, 'FGBD04-TNMG160404CA': 3.5115, 'FGBD04-LPGIL12-8.5-4': 194.694, 'FGBJA1-SBJ-1616-68L': 26.323, 'FGBA03-11X60X100': 230.968, 'FGBA03-3.4X28X60': 51.904, 'FGBJA9-40': 196, 'FGBJ51-BT50XER16-105': 65.414, 'FGBD01-4EN-0.521550': 9.247, 'FGBJ11-C25R6X200': 61.42, 'FGBB01-M9.6': 1.95, 'FGBJ51-ER16-9': 5.922, 'FGBD04-SNHX1203-H': 24.457941, 'FGBD01-4EN-0.5R10D75': 75.9789, 'FGBE14-0.5X3.175X20': 8.452, 'FGBD04-LG123L1-0300': 175.5044, 'FGBD01-4EN-1R10D60': 65.424, 'FGBB01-M6X1.0-6HX': 85.869792, 'FGBD01-4EN-25.832100': 249.15, 'FGBA03-5X50': 335.50002, 'FGBHB550-SCD121-1350': 880.003326, 'FGBD01-4EN-0.5R12D75': 161.819105, 'FGBD04-W-ACP200': 69.052, 'FGBB09-SP-OX-M10X1.5': 10.421, 'FGBD01-4EN-D8.65X100': 69.084, 'FGBJ51-BT40XFMB29-90': 32.28, 'FGBH36-VPS-301C': 72.405, 'FGBD01-4EN-15.820100': 227.8, 'FGBJ09-ECZR/L-25-4M': 65.86, 'FGBJ51-BT40XER25-135': 33.01, 'FGBJ51-BT40XER25-80': 57.04, 'FGBJ10-C5-RF123L25C': 1086.12, 'FGBD01-2EN-2R1D50LY': 12.054286, 'FGBD01-4EN-3X50LY': 10.068, 'FGBD01-50HP-008H': 36.82, 'FGBJ11-BT50': 1.7578, 'FGBD01-D12X100X60L': 120.3243, 'FGBE11-25.06AF-AC3U': 163.064, 'FGBA03-8.8X71X10D128': 623.8425, 'FGBD04-TDT3E-1.5RU': 47.247172, 'FGBD01-D14.21X80L-16': 208.05, 'FGBD01-4EN-8R1X75LY': 14.996, 'FGBD01-2EN-0.5R3D50Y': 4.514, 'FGBD01-4EN4R0.5X50LY': 4.946, 'FGBD01-4EN-1R6D75LY': 10.461, 'FGBD01-4EN-8DX75LY': 15.239, 'FGBDA2-D4X1X100L': 27.807, 'FGBD01-4EN-8DX100LY': 16.379, 'FGBJ11-D80-27-SN': 621.28, 'FGBJA3-WTJNL2020K-16': 41.94, 'FGBDA2-WBET080204MLF': 13.461, 'FGBJ15W-BT50': 16.255, 'FGBJ10-CK6-95': 93.1, 'FGBDA2-SNGW1207-ME': 15.7095, 'FGBD01-4EN-45-2.7L-C': 111.056, 'FGBJ10-C04G-SCLCR03': 173.39, 'FGBJ10-TF9045022R-06': 446.3, 'FGBJ10-A25T-TWLNR08': 269.92, 'FGBJ10-BT50-NBS13': 543.36, 'FGBA03-8.5X10X47X89': 192.622715, 'FGBJ10-C-1124-30': 277.26, 'FGBD01-4EN-7.9XR0.4': 413.800386, 'FGBA01-4X1X50L': 70.98, 'FGBJ10-BT30-ER25-70': 68.82, 'FGBJ51-SSC25-03MM': 11.44, 'FGBA01-4.05X22X6': 224.802928, 'FGBJ10-SBT40XSBLC12': 63.03798, 'FGBJ51-SLC20-18': 25.085714, 'FGBJ52-C12XER16M-80': 30.4575, 'FGBD01-3EN-D25X115L': 637.28, 'FGBD01-4EN-10X25X100': 107.85, 'FGBHB201-PCDD13.9H8R': 1002.27, 'FGBJ51-MY173ESCR16.5': 112.52, 'FGBD04-N123G2-0300': 89.928, 'FGBD04-C5DVJNR35065': 745.446666, 'FGBD01-2EN-6R3X75L': 9.463, 'FGBD01-2EN-1R0.5-H88': 5.811, 'FGBD01-4EN-6R1X60L': 13.996, 'FGBD01-4EN-2X50L': 4.194, 'FGBA03-5.1X6X28X66': 77.8287, 'FGBE10-40.2X25X125L': 572.73, 'FGBD01-4EN-10X25X75': 177.061758, 'FGBJ51-BT40XSLSB8-95': 306.08, 'FGBJ10-SDJCR2020JX': 79.346666, 'FGBJ10-BT40XSBLC8': 66.152, 'FGBD01-R2.5XD5X12': 28.384, 'FGBY02-4EN-D090-L070': 26.396165, 'FGBD01-4EN-8.3X10X61': 121.092825, 'FGBE07-5X45X90': 8.204, 'FGBD01-4EN-10X100L': 24.99, 'FGBE10-18.9716D-105L': 570.496, 'FGBH69-4TX32DX130L': 560, 'FGBD01-4EN-154090': 238.308, 'FGBH21-16X5': 55.995, 'FGBA03-3XD8X100L': 49, 'FGBA03-5.5X44X82L': 162.168, 'FGBA05-10X60': 67.665, 'FGBJ11-BT40FMB3260IL': 116.67, 'FGBD01-4EN-8XR1X100': 117.44, 'FGBD01-4EN-R5.5X80L': 118.16, 'FGBD01-4EN-8XR1X75L': 80.89, 'FGBD01-4EN-0.4RX75': 355.78002, 'FGBD01-4EN-H40XL100': 136.111334, 'FGBJ15-Z-4X0.7': 1.7424, 'FGBD01-4EN-D1640100L': 176.36, 'FGBJ10-BT30-C32-100': 119.705, 'FGBJA3-EVJNL-2525M16': 43.94, 'FGBJA3-EVJNL-2020K16': 43.5, 'FGBD04-N123G1-0300': 54.762, 'FGBB01-PT1-11': 36.64, 'FGBJ10-R220.43-0063': 346.493333, 'FGBD01-4EN-R5X100L': 291, 'FGBJ11-BT50FMB40-45': 152.39, 'FGBJ15-Z-US2245': 8.5635, 'FGBJ51-SLC12-10MM': 19.2495, 'FGBJ09-S40S-MVUNR16': 152.095, 'FGBD04-CCMT060208WP': 17.538085, 'FGBA03-12X17X150': 19.035, 'FGBA03-12X18X150': 20.81, 'FGBC01-M10X15-INOX': 111.75, 'FGBJ15-Z-M2.5X60': 1.702, 'FGBD01-4EN-11.660-R': 19.256601, 'FGBD01-4EN-14.150-R': 33.641948, 'FGBD04-SPMT07T208-LD': 17.816667, 'FGBD01-4EN-11.1X120R': 16.329999, 'FGBD04-4NTE90-432-32': 284.7, 'FGBJ10-HSK-SFC12-130': 204.665, 'FGBJ10-HSK-FMB32X129': 281.69, 'FGBJ51-ER25-16': 5.81, 'FGBJ10-HSK-ADS12L130': 528.88, 'FGBJ51-ADS12-06MM': 57.17, 'FGBB16-M6X1.0': 35.195556, 'FGBD01-4EN-8X15X80': 55.100952, 'FGBJ51-G3-M12': 25.63, 'FGBD04-EPNW0603TN-GX': 5.0616, 'FGBD01-4EN-5.5X20X100': 65.36, 'FGBA03-12-INOX': 5.04, 'FGBJ51-ASD06-06': 26.265, 'FGBJ51-MY171ESBR17.0': 344.06, 'FGBDA2-VNMG160408-KC': 26.832, 'FGBA03-6X80L-6HX': 91.187234, 'FGBJ10-HSKSBLC12X100': 224.6275, 'FGBD01-4EN-10X50X150': 122.893334, 'FGBDA2-TPMN160308-UT': 3.678, 'FGBD01-2EN-1R10100': 23.246, 'FGBD01-4EN-11.2X102': 197.955, 'FGBA03-8.1-ACX70': 312.36, 'FGBB01-M14X1.5': 20.32, 'FGBJ10-HSK-ER25-100': 596.8725, 'FGBJ15-Z-M2.5-7.5': 1.1169, 'FGBJ10-CBH-2523-210': 149.61, 'FGBA03-8.1X10X37': 40.26, 'FGBB01-M12X1.5': 17.54, 'FGBJ51-OZ25-6HD': 4.235, 'FGBD07-D10R135100L': 22.168, 'FGBHB201-PCD-13.9H8R': 1326.6, 'FGBHB550-SCD121-R': 88.2, 'FGBA04-50X120': 6.27, 'FGBD01-4EN-5X20X5X50': 58.244, 'FGBJ10-BT40-CKB3-94': 124.570476, 'FGBD04-A23X1002M5-ME': 92.326072, 'FGBA05-4X60-HD': 6.025334, 'FGBB09-M6X1-6HX-E294': 116.467731, 'FGBD01-4EN-11X30X100R': 29.806, 'FGBB09-T630M': 72.608, 'FGBD01-4EN-60X8.6X75-R': 22.53756, 'FGBA01-8.1X90LR': 13.247, 'FGBD04-GCMN3015-RN': 38.427, 'FGBD01-4.55X7X50X6': 72.048, 'FGBB01-M10X1.5-CH3': 44.717068, 'FGBD01-D20X6X100L': 54.52734, 'FGBJ51-ER16ES': 10.683, 'FGBD01-D8R0.5X100-R': 12.45356, 'FGBD04-QI-LAFG12C25': 45, 'FGBJ10-D2XFL6': 103.995, 'FGBD04-LOGU0303': 14.482, 'FGBA03-6.0-HD': 2.12, 'FGBA03-4.3-HD': 0.846667, 'FGBD04-SNR0013M16': 12.4, 'FGBA02-10-01': 1.72, 'FGBD01-2F-D10R5': 47.968, 'FGBJ51-SLC12-CO': 41.38931, 'FGBA03-D5.55X35X82': 145.032, 'FGBH36-D20-HD': 20.58, 'FGBD01-D4R2850L4F': 6.224, 'FGBA03-5.1X35X82L-R': 63.115818, 'FGBE01-D2.05R1X4': 26.07332, 'FGBD01-D4R1850L': 6.216, 'FGBA03-8.5X10X45X89R': 12.93536, 'FGBDA1-VNGG160402': 54.82, 'FGBD06-R3X15XD6': 6.132, 'FGBA03-4.05X22X6-R': 9.996, 'FGBDA1-TPGH080204LFS': 7.656, 'FGBD04-PVPNR2525M16': 40.41, 'FGBJ51-SLC6-2': 18.395, 'FGBE07-D5.99X12-R': 47.085864, 'FGBJ10-BT40MP': 51.48, 'FGBB09-M4X0.7A-SFT': 26.986, 'FGBA03-6.8X55X109X8': 227.03, 'FGBJ51-D16XL15XD10': 81.52, 'FGBD04-C313100040-12': 361.52, 'FGBD01-15X50X100-R': 14.919334, 'FGBE13-4X90X5X110R': 8.071552, 'FGBDA1-LG123L1-0200': 105.768, 'FGBJ15-Z-DLS3': 3.771, 'FGBD04-D57.718D25': 254, 'FGBJ15-Z-2114': 2.932, 'FGBB01-T620M060': 73.5026, 'FGBD06-68-R42D475L': 16.738, 'FGBA03-8.9X47X89L-R': 12.78, 'FGBDA2-VNMG160408-MM': 10.784154, 'FGBA01-D-67561': 34.61, 'FGBA03-D3.8X23X74': 109.889816, 'FGBE01-D6X15XL50XD6': 15.540684, 'FGBDA1-WNMG080408E': 6.596, 'FGBDA1-LCMF1303M0': 48.66, 'FGBD07-68-D10R155150': 41.045, 'FGBD07-68-D8R130100L': 29.435, 'FGBH36-D10': 11.65, 'FGBA03-6.3X13HXD8': 99.154956, 'FGBDA2-ECH400': 7.057, 'FGBE01-1640HR5.5-SF': 142.8568, 'FGBA03-11.3X12X55': 101.22, 'FGBE01-D8R0X100L-R': 12.44668, 'FGBA03-D6.3X28H': 82, 'FGBD07-D8R12060L': 10.674, 'FGBA03-7.9X8X41X79': 70.032, 'FGBJ51-3-16B18': 10.829596, 'FGBA01-D6.8X105L': 5.548, 'FGBA01-D8.5X121L': 8.32, 'FGBDA1-CCGT60204-P': 22.3, 'FGBDA1-MGMN300-PCD': 33.44, 'FGBJ51-SBL-M16': 1.387, 'FGBJ51-SBL-M12': 12.679, 'FGBB01-M12X1.75X1.5': 43.839764, 'FGBE01-12.0X23.172': 173.3725, 'FGBE01-D8X50HXR1': 112.233, 'FGBA01-8.4X12X100': 81.293334, 'FGBD01-D4XA90': 66.628, 'FGBE01-D9X20H': 60.64, 'FGBJA1-D36X3TXD32': 313.27, 
        'FGBJA1-D32X3TXD32': 273.62, 'FGBDA1-WDMX060420': 14.91, 'FGBE01-16R0.5X16': 155.27, 'FGBDA1-SNMG120412E': 6.426524, 'FGBA03-D5.1XH28': 117.508, 'FGBB01-M8X1.5STD': 68.74, 'FGBB01-M8-ISO2X6H': 48.121054, 'FGBD01-68-D1R0X5': 5.748, 'FGBDA2-DCMT-11T304N': 3.966653, 'FGBA03-10.5': 39.10977, 'FGBA03-6.8': 12.478424, 'FGBA03-8.2': 11.29254, 'FGBD01-4EN-G105-141': 305.925964, 'FGBA03-9.4': 89.743603, 'FGBA03-9.2': 4.82, 'FGBA03-8.6': 23.142996, 'FGBDA2-VNMG-160408GU': 22.2755, 'FGBDA2-TNMG-160404M': 24.94589, 'FGBA03-3.3': 3.114, 'FGBC01-M5X0.8': 6.577798, 'FGBB03-M14X2.0': 0.96066, 'FGBJA5-STFH32-3': 62.334109, 'FGBD01-4EN-10.53075L': 91.823625, 'FGBA11-6': 1.631095, 'FGBD01-4EN-D2050200L': 201.0726, 'FGBJ15-Z-M5X13.1': 0.7965, 'FGBJ51-ER20-d1:6': 13.507313, 'FGBD01-4EN-D83275L': 21.228046, 'FGBD01-4EN-D835100L': 23.882554, 'FGBJA1-S12M-SDUCR07': 300.761, 'FGBJA1-S12M-SCLCR06': 21.8567, 'FGBJ51-SLC12-04': 19.638, 'FGBJ51-SLC12-10': 17.602, 'FGBJ10-BT40XER16-150': 35.524167, 'FGBJ09-2TXD17X150L': 157.5, 'FGBJ51-ER25-09': 5.204, 'FGBA02-8': 0.876, 'FGBJA1-FSTUP1210R09E': 216.831068, 'FGBJ10-BT40-SDC6-100': 69.955, 'FGBJA1-B40WPCLNR1204': 704.174469, 'FGBD07-4ENR16D1875': 18.64108, 'FGBA02-4': 0.34, 'FGBJ52-C20XER20A-60': 26.332255, 'FGBA03-7.1': 8.799, 'FGBB01-PT1/4-19': 109.880301, 'FGBL02-PRCSR-2586': 196.79638, 'FGBJA1-MGNVR3125R-3': 62.59, 'FGBD01-4EN-8X24X60': 39.693058, 'FGBA02-13': 1.222707, 'FGBD07-4ENR14D10100L': 13.16367, 'FGBB09-M2.5X0.45': 11.1111, 'FGBJ09-2TXD20X100L': 280.040173, 'FGBD01-2EN-D52050L': 27.393846, 'FGBJA1-S20RMTUNR16': 38.28875, 'FGBJA1-SCLCR06-10': 92.046568, 'FGBA05-2.1X60': 16.033728, 'FGBD04-GVFR300-020B': 25.008066, 'FGBF02-GSH-500': 111.36, 'FGBD04-DNMG150408PQ': 9.352, 'FGBH36-3D-L-69': 75.1075, 'FGBJA1-S32K-XMSFNR25': 190.088924, 'FGBJ51-A-TPL-20': 66.57795, 'FGBJA1-S12M-SVJPR08': 87.884128, 'FGBJA1-S32S-SVJCL16': 66.617711, 'FGBJA3-WTJNR2020K16N': 
        47.885781, 'FGBJA3-SVLPR1616JX11': 64.734262, 'FGBD04-TNMG160404PS': 6.006044, 'FGBA03-5.1X62X92': 41.684955, 'FGBD01-2EN-154095L': 119.8274, 'FGBB01-PT1/2-14': 76.6161, 'FGBJ10-BT30-ER32-100': 35.633333, 'FGBD04-VBMT160408HQ': 4.993408, 'FGBD04-TNGG160402R-S': 16.162, 'FGBD04-TNGG160408L-S': 24.243, 'FGBD04-VBMT160404GP': 5.227888, 'FGBA03-11.2': 14.745, 'FGBA03-14.4': 19.231477, 'FGBJA1-WEX2030E': 175.245942, 'FGBA03-7.9': 13.674, 'FGBA03-6.2': 8.690052, 'FGBJ51-ER16-6': 9.712, 'FGBE07-5.223866T': 24.997389, 'FGBA03-16.5': 17.937694, 'FGBF03-YZHDKB-01': 33.5121, 'FGBJA1-S25R-PDQNR15': 125.11184, 'FGBA03-12.2': 8.735487, 'FGBD01-4EN-20.250150': 81.497865, 'FGBE07-D16901758T': 64.77, 'FGBD01-4EN-11.53575L': 80.43, 'FGBA03-15.3': 19.839163, 'FGBZ02LD-BT50': 311.46, 'FGBB01-M12X1.75': 20.616, 'FGBDA2-SE1204-NCM325': 5.273526, 'FGBJ15-Z-LCS510': 2.4134, 'FGBB01-4': 4.354488, 'FGBD01-4EN-9.435100': 84.191013, 'FGBA05-3.2X60': 34.399642, 'FGBA03-13.7': 409.01, 'FGBE14-6.2X10.4X8X58': 32.93805, 'FGBJ15-Z-SB-2545TR': 1.945541, 'FGBD04-WCFN3': 9.872753, 'FGBDA3-266RG-16WH01A': 19.95, 'FGBJ50-PS-BT40': 18.255, 'FGBJ12-SEB12N-06-TB': 35.880516, 'FGBD07-2ENR0.254D50L': 45.724, 'FGBJA2-SINL-2420S-16': 72.332276, 'FGBJA3-ETJNL-2525M': 43.94, 'FGBE14-12.418.81283': 76.85545, 'FGBDA3-16IR6RD': 12.286092, 'FGBJ09-MFH20S20033T': 182.218, 'FGBJ15-Z-AE16': 3.312, 'FGBB09-M12X1.25': 176.8875, 'FGBJ15-Z-LCS617': 6.54, 'FGBJ15-Z-LCS511': 2.377, 'FGBJ10-BT40XSCA25.4': 106.845122, 'FGBD01-4EN-20D-150LS': 74.572858, 'FGBJ15-Z-LD-42-20': 5.59456, 'FGBD01-6EN-65525200': 353.225145, 'FGBA03-8.3': 3.693333, 'FGBD04-CCMT060204': 5.617396, 'FGBJA1-SBJ-1608-32L': 48.705579, 'FGBDA2-SEMT1204': 3.334796, 'FGBJA1-C08MSCLCR0610': 146.170758, 'FGBJ09-SS25-DRA200M': 366.450245, 'FGBJ51-BT50XBYB19-13': 288.54, 'FGBA03-12.8': 18.706876, 'FGBD01-4EN-25.54.560': 672.41304, 'FGBA03-10.5X70X135': 261.5846, 'FGBD01-4EN-11.453570L': 196.3475, 'FGBD01-4EN-10.655150': 62.698, 'FGBJ15-Z-BT50-90': 20.366672, 'FGBJ51-BT50XER32-80': 110.793334, 'FGBJ51-BT50XER32-120': 51.404167, 'FGBA03-3.2': 2.1, 'FGBA03-3.7': 1.088, 'FGBA03-2.8': 0.942, 'FGBD01-4EN-9.2770100': 159.678, 'FGBA05-45X60': 114.136, 'FGBJ51-SKS16-6': 26.896522, 'FGBD01-4EN-D4.762575': 61.770975, 'FGBD01-4EN-D18.75251': 356.91, 'FGBD01-4EN-21060L': 10.366368, 'FGBJ10-SCK2-240L': 603.4476, 'FGBJ51-BT50XER20-165': 99.05249, 'FGBJ51-BT50XSBLC12-1': 150.214, 'FGBJ15-Z-SS-4N': 7.21982, 'FGBDA2-HNGX-0906ANSN': 48.665216, 'FGBD04-VNMG160408MU': 24.67719, 'FGBD01-2EN-4R8D75L': 20.862046, 'FGBB09-M12-ISO2/6H': 145.399624, 'FGBJ51-BT50XER40-100': 58.84, 'FGBJA3-ETFNR-2020K16': 41.780126, 'FGBJ51-SKS16-03': 6.4375, 'FGBJ51-SKS16-08': 6.4375, 'FGBD04-TCMT06T102MF': 19.524, 'FGBD01-4EN-1R6D75L': 26.488, 'FGBJ51-BT50MLD32-165': 249.3018, 'FGBD01-4EN-9.13575L': 102.806919, 'FGBD01-4EN-12.825120': 181.256, 'FGBA05-3X90': 80.2319, 'FGBD01-4EN-1R8D100L': 34.348, 'FGBJA3-MVJNR2525M16': 41.965, 'FGBH36-3D-21CZA201': 11.246, 'FGBD01-4EN-0.5R2C50L': 16.549, 'FGBD01-4EN-12.225100': 180.726, 'FGBD01-4EN-5R21575L': 85.8, 'FGBJ51-ER20-03': 6.438333, 'FGBJ51-ER25-03': 6.438333, 'FGBA03-3.4X28X66': 96.426771, 'FGBDA2-WDXT042004G': 23.591226, 'FGBJ51-BT50XER25-135': 90.316667, 'FGBJ12-82523TC06-A18': 683.65, 'FGBJ12-EB20N': 44.55, 'FGBD01-4EN-7.575100': 103.5376, 'FGBJ10-BT50XSBL20125': 92.6, 'FGBJ51-SLC20-16': 23.036849, 'FGBE10-D8R0.5-60L': 79.8, 'FGBD01-4EN-121575': 99.75, 'FGBJ51-BT50XER32-165': 88.63, 'FGBD01-4EN-10304575': 75.286, 'FGBD01-6EN-20816150': 119, 'FGBD01-4EN-3R6D75L': 13.217, 'FGBJ11-D16X100L': 196, 'FGBJ10-BT40XSKS10-90': 78.545, 'FGBJ51-SKS10-10': 17.45, 'FGBE10-10D-133L': 119, 'FGBDA2-LNGX120520ER': 28.848352, 'FGBJ11-PSC20-10': 79.585, 'FGBD04-SPMT060204': 10.911, 'FGBD01-2EN-G105-084': 80.563425, 'FGBD04-DCMT-11T302FA': 17.554972, 'FGBDA2-WNMX-130412MT': 21.10218, 'FGBJ11-HLPGR2525-12': 258.872, 'FGBD01-2EN-D11550L': 17.233, 'FGBA03-10.5X71X118': 381.558, 'FGBJ15-Z-CS70-22': 2.103, 'FGBE07-5.992693': 25.0675, 'FGBD01-2EN-0.5R3D50': 18.098, 'FGBK02-GROGROOVE': 45.11, 'FGBJ51-BT40XER16-100': 96.3325, 'FGBE14-0.3X3.175X20': 9.1105, 'FGBDA2-HNGX-0604-M': 17.244, 'FGBJ51-HDC6-6': 51.255, 'FGBJ09-32A2R090A32': 122.28, 'FGBJ51-BT40XER20-150': 35.525, 'FGBJ15-Z-LGBA-22R/LS': 7.451, 'FGBB01-M6XP1.0': 16.515, 'FGBJA1-C12XSBL6-120': 71.4, 'FGBJ51-BT50SRK 12X100': 385.54856, 'FGBJ10-BT40XFMA31.75': 30.97, 'FGBA03-8.1X150': 3.824, 'FGBE07-17X54X175': 47.376, 'FGBE07-6.528101': 7.934, 'FGBJ51-BT40XER20-70': 48.113333, 'FGBJ09-21.1X20DX110L': 391.53, 'FGBJ51-BT40XER32-80': 48.113125, 'FGBJ51-BT40XER40-150': 40.515, 'FGBJ51-BT40XMEGA20D': 120.23, 'FGBD01-2ED-0.75R50L': 8.837, 'FGBD01-2EN-0.5R650': 4.14, 'FGBD01-2EN-3R50': 6.928, 'FGBJ51-BT40XER20-80': 55.6825, 'FGBJ51-BT50XC32-135L': 408.8867, 'FGBD01-2EN-4R2D50LY': 11.476, 'FGBD01-2EN-0.75R50LY': 8.248, 'FGBZ02-C5-12T': 2317.241428, 'FGBJ51-ER20-10': 9.356, 'FGBJ10-BT50SRK-8X100': 230.104, 'FGBD02-SEET13T3AGFN': 19.108, 'FGBJ51-SSC32-24MM': 9.34, 'FGBE14-0.2X20XD3.175': 7.621429, 'FGBA03-5.5X28X66L': 325.6092, 'FGBHB401-L100XD109': 5081.625, 'FGBA03-6.8X34X8DX88L': 337.6748, 'FGBA03-5.5X28X6DX82L': 147.368, 'FGBJ11-BT50XER32-105': 63.863333, 'FGBJ10-C5-17090-11HP': 1115.74, 'FGBD04-3E-1.5RUL14': 24.274, 'FGBJ51-42OD-16': 96.67, 'FGBDA2-D10X1X50L': 27.21, 'FGBD01-4EN-8R1X60LY': 16.406, 'FGBD01-4EN-8X75LY': 23.28, 'FGBD01-4EN-D21050LY': 3.906, 'FGBD01-4EN-1R3D50LY': 4.514, 'FGBD01-4EN-1R8D75LY': 15.025, 'FGBD01-4EN-D4.0X50L': 15.8925, 'FGBE11-12DX20X75L': 77.828, 'FGBJ11-3TS2580-12': 289.25, 'FGBE10-16D-70L': 44.53127, 'FGBJ51-BT40XER16M100': 30.3075, 'FGBD04-C5DVJNL35065': 530.6, 'FGBD01-4EN-4R0L75': 8.666, 'FGBJ10-6NGE90226-W25': 270.033334, 'FGBDA2-AOMT-123616': 14.3884, 'FGBJ10-R220.48-0100': 476.185, 'FGBJ10-R220.48-0080': 576.085714, 'FGBJA3-MVQNR2525M16': 85.2, 'FGBE07-1.99X20X2': 155.404084, 'FGBD01-2EN-10X40': 105.230001, 'FGBJ51-MY173ESCR39.2': 343.92, 'FGBJ10-MS100TX32': 127.081, 'FGBD01-4EN-EL20-5.0': 31.396798, 'FGBJ51-BT30FMA25.4': 28.383333, 'FGBJ51-SSC25-05MM': 11.44, 'FGBJ10-BT40XSBLC12': 62.984156, 'FGBD01-4EN-4R1X50L': 6.206, 'FGBJ51-173E-48X21': 222, 'FGBJ10-D8.2X89LXS10': 117.07, 'FGBJ10-D12/6X83LXS12': 144.435, 'FGBD01-4EN-60X8.6X75': 231.756021, 'FGBD01-2EN-10R5-100L': 42.402, 'FGBD04-VB1302-F1125': 
        57.062118, 'FGBA03-3.7-HSS': 3.664101, 'FGBJ10-32R123G18B': 272.44, 'FGBD01-4EN-8.1X22X90': 222.436772, 'FGBJ10-GTIR3ES40A20': 174.16, 'FGBD01-2EN-DS16XDC15': 43.52, 'FGBD01-4EN-8X8X41': 110.6712, 'FGBH69-3TX25DX103L': 585, 'FGBJ51-BT50SLRA4-135': 425.72, 'FGBJ51-D20.20': 
        295.28, 'FGBJ51-D16.0': 274.78, 'FGBA03-21X260': 24.15, 'FGBJ10-80LXS20-AC': 420.135, 'FGBD04-TPMT110302PP': 9.816, 'FGBY01-6.8X34X75': 25.534028, 'FGBD04-KGDR1616H': 146.43, 'FGBD04-32X20X22.8': 1132.9, 'FGBD04-DCMT11T302E': 8.1045, 'FGBJ10-BT40XMLD25-85': 114.745, 'FGBD06-R4XD20X110L': 650.78, 'FGBD04-D31XS25X200': 229.58, 'FGBJ51-MY173ESCR30.5': 173.55, 'FGBD01-4EN-10X15X75': 194.1733, 'FGBB09-M6XP1.0-6H': 126, 'FGBD01-4EN-16.5X90': 26.06, 'FGBD01-4EN-8.5H40X10': 99.165, 'FGBJ51-SLC20-8MM': 25.376, 'FGBDA2-AXMT123504ACM': 15.75, 'FGBJ10-6NTF90-463-22': 1151.11, 'FGBD01-4EN-12XR1X100': 145.83, 'FGBA03-12.1X200': 14.68, 'FGBJ11-C25-D39.7X130': 250.98, 'FGBJ11-C25-D40X130L': 268.486667, 'FGBD01-2EN-2R1X10X50': 13.112, 'FGBJ15-Z-MSN12': 17.7708, 'FGBJA2-SINL-1616-16': 30.89, 'FGBJA1-S16Q-STFCR11': 26.435, 'FGBDA2-GMH31060': 147.28328, 'FGBB16-M6X1-S-XPF': 142.983335, 'FGBJ10-R220.43-0100': 907.0925, 'FGBD01-3EN-D8X100': 22.115, 'FGBJ51-BT30XER25-62': 131.806667, 'FGBJ51-ER20-110': 53.28, 'FGBJ51-ER32-150': 64.54, 'FGBJ51-ER20-060': 53.28, 'FGBA03-4.06X50L': 129.63, 'FGBD04-E08K-STUPR09': 70.68, 'FGBD04-AOET11T302': 36.689007, 'FGBJ10-A10L-STLPR09': 108.01, 'FGBA03-8X300': 11.34, 'FGBF01-SKD-RBK120L': 1668.3, 'FGBJA3-GFVR2525M351B': 102.465, 'FGBJ10-BT40BT103': 88.44, 'FGBD04-DVPNR2525M': 96.225, 'FGBJ10-BT40BT105': 88.44, 'FGBC01-1/2X4-REX': 196.25, 'FGBA01-6542-TAPS': 26.56, 'FGBD01-3EN-D20X100': 69.92, 'FGBB02-M22X1.5': 35.41, 'FGBA03-10.5X71X118R': 27.048, 'FGBA03-11X71X118R': 28.671, 'FGBJ10-SBLC12-170': 132.7225, 'FGBD01-4EN-9.115100R': 20.5036, 'FGBD04-D14X150L-SC05': 134.216667, 'FGBA03-8.1X10X103': 101.42, 'FGBD04-19.5X100X179': 373.95, 'FGBB16-M6X1-RH7': 57.7464, 'FGBJ10-HSK-ADS12L180': 829.889334, 'FGBB01-M6X1.0-V-NRT': 60.0534, 'FGBA03-5.6X44X82': 78.838, 'FGBA03-5.5X15X55-JP': 35.193334, 'FGBD01-4EN-13X14X100': 301.334508, 'FGBD04-DCMT11T308MM': 24.9, 'FGBA03-4.5-INOX': 2.19, 'FGBD01-4EN-G104150EX': 149.295844, 'FGBA13-71': 20.22, 'FGBD01-2EN-6X90X100': 117.431024, 'FGBA03-16INOX': 8.55, 'FGBA03-18INOX': 11.17, 'FGBJ51-ASD12-12': 27.981, 'FGBJA3-25-MVQNR2020': 136.11, 'FGBD01-4EN-4R1X75L': 8.824, 'FGBA13-75': 13.81, 'FGBE07-25.5X70L': 
        236.358, 'FGBJ10-HSK-SBLC6X100': 224.627143, 'FGBJ10-HSK-FMB22X100': 228.875, 'FGBD01-4EN-D45X150L': 337.5382, 'FGBJ10-HSKSBLC20X100': 228.873333, 'FGBD04-DCMT11T308E': 10.732, 'FGBD01-2EN-B051A08': 203.760452, 'FGBB09-M5X0.8-HD': 11.658, 'FGBB09-M8X1.25-HD': 12.106666, 'FGBD04-B32HBA35-125': 302.9, 'FGBJ51-SNBC20AA-35': 1534.84, 'FGBB01-M8X1.25-YA': 8.394, 'FGBA01-BLESIYA': 7.1, 'FGBD01-6EN-8X8X100': 90.830814, 'FGBJ10-CB3-1010-90': 201.02, 'FGBE07-D39.8X15X120L': 170.94, 'FGBD04-2R090A32SLN12': 138.35, 'FGBD01-4EN-D13.02X80': 284.916388, 
        'FGBD07-D6R0.52075L': 7.409, 'FGBD01-D1040100L': 18.628, 'FGBJ51-OZ25-8HD': 4.235, 'FGBD07-68-R125D1075L': 54.264, 'FGBD07-68-R111D450L': 6.138, 'FGBD07-68-R0.55D450L': 15.078, 'FGBD01-2EN-1R650L': 10.309, 'FGBE10-17.7816D-105L': 1081.355, 'FGBD01-D41150L4F': 7.7268, 'FGBD04-6R32-C32': 78.11, 'FGBJ51-ER25-10MM': 11.86, 'FGBD04-D20X8-CC06': 109.867778, 'FGBD01-D5X10.5XD6X60': 46.902, 'FGBD01-4EN-6X6X15X60': 19.0107, 'FGBD07-68-R120D81004': 28.885, 'FGBA01-B052A': 115.56, 'FGBD04-4NHT060310R -F': 25.7565, 'FGBD01-5X35X20X80L': 167.6262, 'FGBJ10-BT40-FMB22250': 83.4, 'FGBJ10-BT40-TE06-90': 119.65, 'FGBA01-D5.1X44LX82L': 111.447, 'FGBJ10-21CD32': 258.26, 'FGBB01-M20X1.5': 110.826666, 'FGBE07-D5.99X12X40': 327.144666, 'FGBA03-3.5-HD': 1.232, 'FGBJ10-BT50XSBLC6': 117.52, 'FGBD04-D63X8': 253.59, 'FGBJ15-Z-5512031-01': 3.788, 'FGBJ51-SDC06-4-HD': 14.066667, 'FGBDA1-CCMT09T304': 5.579, 'FGBD07-68-D2R15D450L': 15.078, 'FGBD04-TR-V13JBR': 139.85, 'FGBD04-SAM4-150': 128.81, 'FGBJ51-BT8-02': 23.395, 'FGBA03-3.8X4X26X74': 74.012, 'FGBDA1-14I1.5ISO': 66.01, 'FGBE07-9.03X36-R': 16.250316, 'FGBE01-11.4X30X50-R': 14.4408, 'FGBE07-10.15-R': 8.630134, 'FGBD01-12.0X25': 73.445, 'FGBD01-15.0X40': 155.63, 'FGBE01-D100L075/4-R': 10.5625, 'FGBD01-D2550L4F': 2.786, 'FGBD01-8X48C': 173.870691, 'FGBJ51-D21XL7XD10': 91.97, 'FGBDA1-MM1125': 23.028, 'FGBA03-9.5X40X10X90': 177.66, 'FGBD04-6R32-C32-150': 81.75, 'FGBD04-WNMG0804': 18.241419, 'FGBD04-D26.05-WC04': 155.674286, 'FGBJ51-SLC12-CO4': 38.446, 'FGBJ10-HSK100A-ATC': 830.06, 'FGBD06-3T1020-8.0': 170.73, 'FGBE01-D8R0.5X50X100': 76.609524, 'FGBE01-D8R1.0X30M50': 75.359, 'FGBDA2-TPGH090204': 9.58, 'FGBA02-12X260': 2.46, 'FGBDA2-QI-NG-0300': 30.28, 'FGBD01-D15X43X100L': 102.288, 'FGBE07-12X50X110XHD': 9.2, 'FGBJ10-BT50-ATC': 666.05, 'FGBD07-D4R12075L': 14.72, 'FGBJA3-SNR0016K16': 23.09, 'FGBC01-M10X15-DONG': 15.18, 'FGBDA1-ZOMT160516ZER': 11.90715, 'FGBB01-PT1/4-19HD': 8.32, 'FGBD04-ECZR-25': 70.65, 'FGBDA1-XDMT080620': 13.284, 'FGBD04-PC-20X9X12': 144.79484, 'FGBE01-4X10X50': 15.6333, 'FGBDA1-CNMG120412E': 5.945, 'FGBJ10-BT40-FMB27105': 46.79, 'FGBDA2-ADMX11T': 17.801484, 'FGBJ10-GFML2525M': 96.51, 'FGBE01-D6R1X75LX4F-R': 4.993333, 'FGBE01-D8.3X3.9H': 45.92, 'FGBA03-6.3X34X79X8': 71.25, 'FGBJ10-BT50XSBL6': 160.14, 'FGBE01-12X30X80X12': 89.1, 'FGBDA1-MGMN300': 9.158, 'FGBJA1-D25XD33': 99.14, 'FGBE01-5X6X17': 16.45, 'FGBA05-4XA60X65X10': 8.724, 'FGBDA1-APMT160410': 15.624, 'FGBDA1-YCMU090716ZER': 16.434434, 'FGBA01-AM-D13.5': 196.884022, 'FGBE01-D15X40HXD16': 65.617392, 'FGBDA2-TPGH-160304L': 32.843172, 'FGBDA2-AXMT-123508PE': 10.921332, 'FGBD01-4EN-9-70': 27.972032, 'FGBD01-4EN-D160-L100': 418.881981, 'FGBA03-12.1': 34.243948, 'FGBD01-4EN-1R10D75L': 86.376, 'FGBD01-2EN-G105-8.6': 150.96155, 'FGBA03-9.3': 0.01, 'FGBC01-M10X15': 102.68, 'FGBDA2-TBGH-060104L': 12.0352, 'FGBF01-1440-LI': 116.28, 'FGBE04-25X52X8': 12.286092, 'FGBD01-4EN-D090-L075': 130.518521, 'FGBDA2-AXMT-123504PE': 8.448882, 'FGBD01-2EN-2DX16X50L': 7.039152, 'FGBA02-6X160': 1.186667, 'FGBA02-14X160': 1.95, 'FGBC01-M6X1.0': 9.379188, 'FGBB03-M8X1.25': 0.503203, 'FGBJA8-SBU25-32': 154.874174, 'FGBA03-4.5': 2.594, 'FGBJ10-BT40XFMB40-60': 32.736, 'FGBD01-4EN-G124-080F': 46.602434, 'FGBJ10-BT40X31.75-45': 34.10816, 'FGBD04-GBA32L300-020': 52.232001, 'FGBH35-3-16MM': 4.74, 'FGBJ51-ER40-24': 8.744, 'FGBJ51-A-12MM': 18.315, 'FGBJ51-SLC32-16': 11.431175, 'FGBJ51-SLC32-20': 11.447356, 'FGBJ51-ER32-6': 32.7856, 'FGBJ51-ER32-16': 22.992, 'FGBJ11-KSHR125B08': 502.74, 'FGBJ51-ER32-12': 5.794, 'FGBE07-D1244601416T': 28.48378, 'FGBD06-R0.52204602T': 17.985714, 'FGBA03-7.6': 3.751147, 'FGBA03-4': 1.183, 'FGBA03-5.3': 1.847, 'FGBD04-MGMN150-G': 9.810876, 'FGBA02-14': 2.37, 'FGBA02-22X260': 5.32, 'FGBDA4-16ERAG60': 16.287, 'FGBDA2-DCMT-11T302MQ': 7.49879, 'FGBD07-4ENR13D50L': 13.16367, 'FGBD01-4EN-7.5206510': 17.6732, 'FGBJA6-01-E12-040': 93.3715, 'FGBA03-4.2': 3.094, 'FGBJA1-S20R-SDUCR11': 60.34, 'FGBD04-CCMT09T304': 11.435428, 'FGBJ51-A-6MM': 37.02, 'FGBJA3-GFVSL255M': 26.121005, 'FGBA03-10.3X70X135': 12.022466, 'FGBD01-4EN-10DX100L': 167.939023, 'FGBE07-D6605234.42.5': 62.166151, 'FGBH36-CSR-10L': 25.16, 'FGBD01-4EN-D6.516.38': 8.245996, 'FGBD07-4ENR13D60L': 17.202878, 'FGBD01-4EN-D2075150L': 591.422932, 'FGBJ10-BT40XER20A-70': 28.82625, 'FGBJ10-BT40MLD32105': 107.66, 'FGBJ51-A-20MM': 30.909879, 'FGBD04-CCET030102R': 28.160444, 'FGBA03-4X30LX72L': 40.714311, 'FGBA03-5.6X45LX6X90': 50.89178, 'FGBJ15W-ISO-40': 10.22, 'FGBA03-2.2X5.5X6DX62': 45.884, 'FGBA03-3.5': 3.168516, 'FGBD01-2EN-164580L': 308.565, 'FGBDA4-3HER11WVKX': 35.426368, 'FGBD04-5X20X5': 23.764478, 'FGBJA1-S25R-SDZCR11': 37.314606, 'FGBJ10-BT30-ER20A-70': 62.705, 'FGBJ51-KS-22.8X55L': 112.817133, 'FGBD04-TGTN3-OM4010': 5.183205, 'FGBJ09-25.4X2TX110L': 238.122852, 'FGBA03-5.1X52X94X6': 12.13138, 'FGBA03-6.9X69X113X8': 44.571, 'FGBD04-GB43R250': 78.942, 'FGBJA3-PCLNR2525M-12': 39.254342, 'FGBD06-R3256D100L': 12.913329, 'FGBJA3-MTJNR2525M16': 37.731466, 'FGBE07-7311096T': 11.18273, 'FGBF04-GD7235': 1680, 'FGBJ51-BT50XER16A-16': 63.763, 'FGBDA2-SEKW1204AFN': 4.481921, 'FGBA03-13.5': 49.378401, 'FGBD01-4EN-1340120L': 86.092695, 'FGBJ51-BT50XFS60F-75': 152.741059, 'FGBA03-7.3': 8.678325, 'FGBJ51-9.9': 104.6918, 'FGBJ51-22.6': 140.303992, 'FGBJ15-Z-CP50-22': 5.598, 'FGBJ15-Z-SB-3060TR': 1.948223, 'FGBA03-3.4': 3.160152, 'FGBJA8-SGTBU20-26': 42.982408, 'FGBJ12-SEB16N-09-TP': 35.880516, 'FGBDA2-R390-1704SUS': 8.8104, 'FGBD04-ZXMT05T203GH': 18.942, 'FGBJA3-SNL0032S16': 65.81835, 'FGBJA1-SBJ-1630-90L': 48.705579, 'FGBJ15-Z-CS6-0306': 0.618, 'FGBDA2-RDHX12T3MOSL': 40.571535, 'FGBJA3-MTJNR3232P-16': 65.81835, 'FGBE07-11.0430754T': 105.246, 'FGBJ15-Z-CS18': 0.877578, 'FGBJ15-Z-CS30': 0.861, 'FGBJ51-ER25-14': 10.074, 'FGBB09-M18X1.5': 322.617108, 'FGBD04-CCGT09T304UM': 14.455816, 'FGBJ10-BT40XSBL12100': 64.842, 'FGBA03-22': 29.55, 'FGBDA3-14-14NPT': 92.14569, 'FGBJ09-D39.9X24.5': 309.785034, 'FGBB09-M10-ISO2/6H': 149.513944, 'FGBA03-2.3': 0.9163, 'FGBD01-4EN-D47.545': 21.67239, 'FGBD01-4EN-D610.557': 27.97, 'FGBD01-4EN-1035150L': 39.827542, 'FGBJ51-BT50XER40-165': 238.792836, 'FGBA03-7.4X45CX87L': 96.417987, 'FGBH36-WH-P1': 38.46, 'FGBD01-2EN-0.25R0.5C': 18.1825, 'FGBD01-4EN-8X50L': 41.244, 'FGBJ51-SKS16-05': 6.4375, 'FGBJ51-SKS16-14': 6.4375, 'FGBDA2-HNGX-0604ANSN': 31.701724, 'FGBD01-2EN-0.5R51550': 25.604, 'FGBD01-4EN-10DX75L': 43.26, 'FGBD01-4EN-670100': 94.188108, 'FGBJ51-SKS16-09': 6.4375, 'FGBD04-TNMG160404E': 7.484972, 'FGBDA2-CCMT-060204HQ': 33.855952, 'FGBD01-4EN-20D-100L': 125.486, 'FGBJ10-BT50XFMA37.75': 55.795, 'FGBJ51-393CGS-251856': 137.29, 'FGBD01-4EN-13.22575': 238.752, 'FGBJ52-M3-29': 192.885, 'FGBB03-M12.7X1.75': 14.8575, 'FGBD01-4EN-7.52575': 131.213776, 'FGBE07-6.06': 334.797944, 'FGBA03-8.6X47X89': 15.032, 'FGBD01-2EN-0.25R650': 37.589, 'FGBD01-4EN-0.5R2650L': 
        30.714, 'FGBD01-4EN-6.062575': 47.1716, 'FGBD01-4EN-1R42050': 17.06, 'FGBJ51-SKS16-15': 21.8325, 'FGBJ10-BT40XBYB29150': 321.89, 'FGBD01-4EN-D1X4X50L': 9.023077, 'FGBJ12-930B50HD25106': 589.41, 'FGBDA2-TPGP080204': 16.479, 'FGBJ51-BT50XER25-150': 63.71, 'FGBJ51-ER32-9': 13.14, 'FGBE10-D10R1-75L': 237.596212, 'FGBA03-5X27X60': 90.825, 'FGBJ10-BT40X31.75-90': 34.595, 'FGBD04-TPMT-090204HQ': 20.57134, 'FGBD01-4EN-1R4C60L': 18.225, 'FGBD01-4EN-1R6C60L': 22.706, 'FGBE10-25D-90L': 309.57, 'FGBA03-8.8X47X89': 169.733079, 'FGBD01-4EN-14.150100': 234.2484, 'FGBB01-PS1/4-19': 100.302, 'FGBD01-2EN-5.82866': 58.4145, 'FGBJ51-PJC20-10': 57.26, 'FGBJ51-SLC12-07': 20.964, 'FGBE07-9.03X36X125L': 231.105427, 'FGBE10-6D-75L': 82.352, 'FGBJ15-Z-PT1/8': 1.017667, 'FGBD01-4EN-625100': 40.7287, 'FGBD04-TDT6E-3.0': 72.30463, 'FGBA03-3.8X28X60': 51.904, 'FGBJ15-Z-BT50-90-G': 12.216, 'FGBD01-2EN-1R21050': 26.533334, 'FGBJ51-BT50BKM32090M': 298.46, 'FGBDA2-TNMG-160404MS': 15.57, 'FGBA05-1X60': 16.966, 'FGBD04-TCMT110204N-SU': 19.088839, 'FGBD01-2DMS-060': 59.532, 'FGBA03-10X100': 254.28, 'FGBD01-4EN-0R6D75L': 52.868, 'FGBD01-4EN-0.5R1550': 19.496, 'FGBJ51-BT50XHBL20-70': 190.64, 'FGBD01-4EN-17.820100': 227.8, 'FGBE07-833117': 20.844, 'FGBDA2-SE1204-X45': 10.385, 'FGBJA1-E16X-SDQCR07-20A': 299.45, 'FGBHB61A-AOET11T304': 37.332, 'FGBJ15-Z-D-T08P/T15P': 7.484286, 'FGBA03-10X45X75': 182.5692, 'FGBEE11-16X110': 144.81, 'FGBA01-8.0X150': 291.72, 'FGBJ51-BT50SRK 6X100': 459.61, 'FGBD01-4EN-9.115100': 127.084, 'FGBJ51-BT40XER25-100': 93.844, 'FGBEE11-HA-HP214': 422.290684, 'FGBJ51-ER25-12': 10.0725, 'FGBB01-M10X1.5-RN': 4.335, 'FGBA03-12.1X150': 10.04, 'FGBH36-VPS-302': 26.44, 'FGBJ51-BT40XER32-70': 48.113137, 'FGBJ51-BT40XER32-200': 101.584, 'FGBJ51-BT40XER32-100': 52.27, 'FGBD01-2EN0.5R51550Y': 8.246, 'FGBJ51-SSC32-25MM': 8.922, 'FGBJ10-BT50SRK12X100': 230.091, 'FGBJ10-MDJNL-M15A': 97.53, 'FGBJ10-BT50SRK16X100': 575.5, 'FGBJ10-25B-5D-25': 59.775, 'FGBJ10-LNGX120508ER': 226.04, 'FGBD01-4EN-D100-R': 35.47977, 'FGBD01-4EN-8X24X60-R': 12.813213, 'FGBHB501-D6.6AP20': 857.459824, 'FGBE11-D40X16X115L': 142.956, 'FGBJ10-MCK6-85': 186.20876, 'FGBA03-3.8X24X66L': 154.774095, 'FGBHB201-PCD-D13.9H8': 3441.193232, 'FGBA03-5.8X29X6DX82L': 154.736, 'FGBA03-10X22X10DX80L': 143.684, 'FGBA03-3.8X23X4DX74L': 299.355125, 'FGBJ10-VPGT080202MP': 22.9215, 'FGBD04-CCMT09T308N': 6.068334, 'FGBD04-TDT3E-1.5RU-9': 36.4584, 'FGBD01-2EN3R1.5X50LY': 5.556, 'FGBD01-4EN-1R4D50LY': 4.5, 'FGBD01-2EN-0.25R650Y': 9.78, 'FGBJA3-S12MSTLPR1114': 51.67, 'FGBJ51-FMA31.75-100': 81.45, 'FGBJ10-CB3-2525-110': 182.6, 'FGBD03-6NGU060408R-M': 80.83212, 'FGBJ10-A40T-TCLNL12': 340.03, 'FGBJ51-SLC12-20MM': 20.936263, 'FGBJ51-THC14348': 104.17, 'FGBJ10-CNMG120408NGU': 6.198, 'FGBDA2-SCMT09T308-VP': 5.417, 'FGBH35-0.5-16MM': 5.45, 'FGBJ51-BT40FMB22-60': 86.865, 'FGBJ10-BT30-ER16A100': 71.266666, 'FGBJ51-BT30FMB22-45': 26.856667, 'FGBJ51-BT30MLD25-90': 31.3525, 'FGBJ51-SSC25-08MM': 11.44, 'FGBJ51-SSC25-12MM': 11.44, 'FGBJ51-SSC25-16MM': 11.5315, 'FGBD01-4EN-10X30': 130.8, 'FGBD04-A32STWLNL0604': 342.5225, 'FGBJ10-D8.0X63LXS8': 73.2, 'FGBA01-2.4X3X12': 119.12, 'FGBD04-C5DTFNR17090': 531.066666, 'FGBD04-SDUCR13080': 1118.173334, 'FGBD01-4EN-23X30X110': 924.3534, 'FGBJ10-RPMT1204MOER': 11.1112, 'FGBD01-2EN-12X60X90': 122, 'FGBD01-4EN-20X75X6': 81.483318, 'FGBD01-4EN-R7X14X26': 188.240001, 'FGBJ51-D24.00': 324, 'FGBD04-PCLNL27140': 1119.14, 'FGBD01-4EN-11X30X100': 389.466468, 'FGBJ11-TER2020K16': 48.015, 'FGBA03-3.4X28X66L-R': 50.930194, 'FGBD04-D39.6XS25X200': 126.71, 'FGBJA3-GFVR2020K351B': 92.175, 'FGBD04-VNMG160404MQ': 10.02, 'FGBY02-4EN-D100L073R': 18.8647, 'FGBH70-2TX20DX75L': 544.444, 'FGBD01-4EN-9X10X75': 169.391663, 'FGBA03-5.5X9.3X57': 75.84, 'FGBA03-7.6XD8X114L': 206.34, 'FGBJ10-BT40ER40-80IL': 124.44, 'FGBJ10-BT40HSC06-090': 280, 'FGBJ51-BT40ER32100IL': 110.44, 'FGBD01-4EN-25XD8X60L': 157.5, 'FGBD01-2EN-1R0.5X2X6': 13.244444, 'FGBD01-4EN-0.5R4D50L': 4.652, 'FGBD04-TPKN-DC9320': 20.989428, 'FGBD04-WEZ11016E02': 123.62, 'FGBJ15-Z-BT30X45': 10.2825, 'FGBJA2-SINR-1616-16': 30.89, 'FGBD01-3EN-D10X100': 28.818, 'FGBJ51-BT30FMC22-35': 31.725, 'FGBJ51-BT30-A227-085': 133.04, 'FGBJ51-ER16-1000': 53.28, 'FGBD01-4ENL-D12X80L': 165.33, 'FGBD01-4EN-R0.5X150L': 180.78, 'FGBE07-12X50X110': 413.1975, 'FGBJ15-Z-DLS4': 4.26, 'FGBA03-9X10X89': 115.272, 'FGBJ51-MY173ESCR21.5': 98.2, 'FGBB02-M27X1.5': 101.82, 'FGBB02- M6X1.0': 10.582, 'FGBJA1-WEX2025E': 193.2, 'FGBA01-13-ACF75': 287.62, 'FGBJ51-SLC12-6MM': 19.3995, 'FGBJ15-Z-PSB30C': 31.5675, 'FGBA03-10X150': 8.6, 'FGBD04-D13JCR2020K': 111.01, 'FGBJ15-Z-BT50-90-C': 17.704, 'FGBD01-4EN-D060L060R': 18.3808, 'FGBD04-15.4XC20X125L': 110.23, 'FGBB02-M12X1.5': 13.28, 'FGBA03-8.5X10X47-R': 25.7408, 'FGBDA2-TPGT080204LFZ': 10.41, 'FGBJ10-BT40-TE8X90': 125.814, 'FGBD04-SOMT070306DP': 17.422, 'FGBJ10-HSK-SFC10-160': 226.67, 'FGBJ51-ER16-D7': 9.062, 'FGBB16-M6X1-VP': 56.564, 'FGBB16-M6X1X80L': 79.18, 'FGBD01-4EN-D6R1X75L': 19.514, 'FGBA03-8X90X100': 56.094, 'FGBB16-M6X1-TE713316': 35.2, 'FGBD01-4EN-6X6X65': 43.55625, 'FGBD04-D6X80L': 51.156, 'FGBD04-DCMT11T304MF': 43.845356, 'FGBD04-VCMT160404N': 22.965, 'FGBZ02LD-HSK100A': 358.18, 'FGBD04-ASR0620C2040': 66.46, 'FGBD04-ASR0650226T': 80.325, 'FGBJ10-HSK-FMB32X90': 228.87, 'FGBJ10-HSK-FMB40X160': 341.11, 'FGBB16-M6X1-TIN': 49.491748, 'FGBJA3-25-MVQNR2525': 146.22, 'FGBJA60-CCMT060202': 24.501, 'FGBD01-4EN-D8R1X100L': 32.582, 'FGBA03-5.55X30X6X80': 118.316, 'FGBJ10-MO080R-ALC22': 456.853333, 'FGBD04-A23X1203M6-ME': 111.971912, 'FGBB01-M9.6X2.0': 18.66, 'FGBDA2-TPKN-1603PDSR': 13.830732, 'FGBJ10-BT40TE8X120': 160.52, 'FGBJ10-BT40XSBLC12-150': 126.718333, 'FGBE07-D39.9X15X120L': 170.94, 'FGBJ10-HSK-AR-120': 432.715, 'FGBD01-4EN-HAR050M': 116.07924, 'FGBA03-6.8-KC7325': 187.557, 'FGBJ51-OZ25-16HD': 4.235, 'FGBD01-4EN-1R82575L': 18.628, 'FGBD01-2EN-0.5R250L': 6.139, 'FGBD07-D6R12075L': 7.184, 'FGBD07-D4R111D450L': 5.927, 'FGBD07-D2R0.55D450L': 5.504, 'FGBD07-68-D6R11550L': 19.06044, 'FGBD06-68-R0.2550L': 11.536, 'FGBHB602-SCM270R': 43.8, 'FGBD01-4EN-4153089': 181.31508, 'FGBA03-8.9X47X89L': 294.488, 'FGBD01-4EN-1.5R1640': 283.503999, 'FGBJ10-BT40-AK3-095': 97.21, 'FGBJ10-BSH32': 292.358, 'FGBD01-2EN-1R4450L': 6.229, 'FGBE10-16D-95L': 304, 'FGBD01-D82575L3F': 9.852, 'FGBD01-4EN-0.5R8X80': 9.353398, 'FGBJ51-DC12-120-HD': 63.06, 'FGBA03-3.4-HD': 0.61, 'FGBA03-6.8-HD': 2.442, 'FGBB09-M4X0.7-HD': 7.98, 'FGBD07-68-D4R11275L': 13.626, 'FGBJ10-MO-125R-AL': 597.51, 'FGBA01-D8.8X75XSD10': 359.286844, 'FGBD04-25X25DX2T': 124.57, 'FGBE01-D16X50X100': 194.816055, 'FGBD04-GNDFR2525M-050': 220, 'FGBA01-D8.8X10-R': 35.933172, 'FGBA01-D5.55X30': 141.1864, 'FGBD01-4EN-8840100': 69.664706, 'FGBD01-4EN-2R20100L8': 149.634332, 'FGBD01-11XC02XR0.5': 208.073104, 'FGBE01-D12X25X100': 155, 'FGBD04-WNMG': 12.4455, 'FGBD01-D8X1C47XL100': 102.141, 'FGBD01-D8X25XD8X75L': 34.888, 'FGBB09-M6X1-ISO2/6H': 105.4624, 'FGBD04-QI-LAFG05C25': 358.18, 'FGBJ10-CXS-A25': 135.38, 'FGBB01-T34-R45H01': 115.00977, 'FGBA01-D5.55X28XD6': 120.387291, 'FGBJ11-D80X13XC20': 265.59, 'FGBJ51-SDC08-6-HD': 14.08, 'FGBB01-T34A-R45H01C': 116.078475, 'FGBD01-D1040120L3F': 27.9, 'FGBDA1-RCMT10T': 20.574, 'FGBD04-SPMT09T308': 66, 'FGBJ10-BT50FMB22-105': 67.8425, 'FGBA03-10.5X65X118-R': 14.86, 'FGBA03-11X65X118-R': 15.50618, 'FGBE01-D8.5X25X75D10': 54, 'FGBJ51-DC06-120-HD': 128.52, 'FGBD04-TL90XSD25': 703.44, 'FGBE01-10R0.5X35X75-R': 9.54, 'FGBA03-3.8X23X74X4-R': 9.844166, 'FGBE01-13.02X30-R': 15.264, 'FGBE01-10R0.2X1.8X30': 88.613294, 'FGBA03-6.8X42.8X91L': 100.739134, 'FGBDA2-VNMG160402': 7.576684, 'FGBDA1-SM-E': 9.257, 'FGBE07-D10.165': 232.71, 'FGBA03-6.8X8.0X34': 63.371538, 'FGBDA1-PR1535NA': 7.141044, 'FGBD04-SDJCR2525M11': 18.52, 'FGBD04-C3LC2085': 971.27, 'FGBD01-D160L100-R': 21.382713, 'FGBD01-D090L075/4-R': 8.885662, 'FGBE01-D10R1.5X75L-R': 9.352, 'FGBDA1-6NGU060408': 16.323, 'FGBJ10-BT40SHR10-90': 116.339091, 'FGBDA1-SDD8330': 12.44815, 'FGBJ51-BS165': 174.37, 'FGBE01-D1540HD16100L': 132, 'FGBEE11-D16R5.5': 138.959234, 'FGBDA2-LOGU030310JM': 7.67, 'FGBE07-1655170XHD': 12.48, 'FGBHB101-16XR5.5': 377.19, 'FGBD07-D2550L': 2.704, 'FGBD06-R2D475L': 4.072, 'FGBJA3-SER1616K16': 23.09, 'FGBH36-4-10-HD': 6.24, 'FGBDA1-VBMTSDH525': 9.670302, 'FGBDA1-LCMF0316MO': 39.819, 'FGBD01-A20X5X80L': 94.144, 'FGBJ15-Z-M2.5': 0.7928, 'FGBD07-D10R150150L': 43.26, 'FGBJ15-M3.5-HD': 1.6638, 'FGBB01-M22X1.5': 13.73, 'FGBD04-6NTE90': 138.437143, 'FGBE01-D10R1X75L-R': 7.553333, 'FGBE07-9.03X123L-R': 9.407534, 'FGBA03-D5.1XD6.2X16.5': 70.884616, 'FGBD04-MCLNR2020': 26.012, 'FGBD04-25X25X160-3': 75.94, 'FGBJ51-BT40SBL670HD': 63.63, 'FGBD04-D25-10': 28.736666, 'FGBA03-6.3X7X42X74': 57.06, 'FGBE01-D6.85X13X90': 195.6, 'FGBE01-D8.4X15X90': 195.6, 'FGBDA1-CCMT09T304V': 5.642882, 'FGBD07-D8R4X30X150L': 36.24, 'FGBDA1-ENMU100412': 12.4876, 'FGBA05-4X10X4.5X65': 15.5475, 'FGBA01-8.73X25X75': 87.592, 'FGBD06-68-D8R4X100L': 20.616, 'FGBA01-6.85X10X75': 73.36, 'FGBB01-M10X1.5X1.5': 31.507344, 'FGBE01-10R5X18': 71.687164, 'FGBE13-D4X90X5X150L': 87.25662, 'FGBD04-D25XD20': 214.09056, 'FGBDA1-VBMT160408E': 7.620038, 'FGBE01-16R5X16': 154.728334, 'FGBD01-D080-H50R1-R': 12.088, 'FGBB01-A-SFT': 24.714006, 'FGBE01-D16X40HXD16': 65.6175, 'FGBJ10-BT40AST0890': 88.33, 'FGBA03-D5.1X35H': 127.276, 'FGBDA1-VNMG60404E': 
        7.69596, 'FGBJ51-26X29.7': 278.473334, 'FGBJA1-MFH17': 55.3, 'FGBA01-11.2X50X100': 59.47, 'FGBA01-8.2X60X90': 51.7}

        # Check xem có phải Manager không?
        if role < 100:
            ret = {
                'status':False,
                'message':'Sorry, permission denied!'
            }
            return jsonify(ret), HTTP_403_FORBIDDEN
        
        # Check xem có permission không?
        id_permission = CNC_SPECIFICATIONS_REPLENISHMENT_VIEW
        binary_number = bin(int(permissions, 16))[2:]

        cursor.execute("select count(*) from [KnifeCNCSystem].[dbo].[Permission_Name]")
        num_permissions = cursor.fetchone()

        binary_number = binary_number.zfill(num_permissions[0])
        permission_value = binary_number[-id_permission]

        if not int(permission_value):
            ret = {
                'status':False,
                'message':'Sorry, your role does not have this permission!'
            }
            return jsonify(ret), HTTP_403_FORBIDDEN
        
        # Lấy dữ liệu datetime_start và datetime_end
        date_start = request.json['date_start']
        date_end = request.json['date_end']
        product_name = request.json['product_name']

        # Từ date_start, date_end -> list ra các work_order trong bảng CNCtool_history có thời gian bắt đầu chạy thực tế nằm trong [date_start, date_end]  
        cursor.execute("select a.Work_order, MIN(CONVERT(date, a.TimeReplace)) from [KnifeCNCSystem].[dbo].[CNCtool_history] a, [KnifeCNCSystem].[dbo].[Work_order] b where a.Work_order = b.Workorder and b.Productname = '"+ product_name +"' group by a.Work_order, b.Productname having '"+ date_start +"' <= MIN(CONVERT(date, a.TimeReplace)) AND MIN(CONVERT(date, a.TimeReplace)) <= '"+ date_end +"'")
        main_infors = cursor.fetchall()

        # Nếu lấy dữ liệu ra trống
        if main_infors == None or len(main_infors) == 0:
            ret = {
                'status':False,
                'message':'Not Exist Data'
            }
            return jsonify(ret),400
        
        # Nếu có dữ liệu lấy về
        ret = {
                'status':True,
                'message':'Success',
                'data':{} # [{'machine1': aaa, 'knives_data': [{}]}]
            }
        
        work_order_infors = {}
        # Lấy thông tin các {work_order: time_start}
        for item in main_infors:
            work_order_infors[item[0]] = item[1]

        # Duyệt qua toàn bộ product_name (keys của main_infors_dict) để lấy dữ liệu
        '''
        Structure: [{'product_name': aaa, 
                    'tooltype_list': [bbb,...], 
                    'specifications': [ccc,...], 
                    'unit_prices': [ddd,...], 
                    'units': [eee,...], 
                    'datetime_data': [{'datetime':xxx, 
                                    'planned_data':{'product_quantities':xxx_1, 
                                                    'product_money':xxx_2, 
                                                    'quantity_list': [xxx_3,...], 
                                                    'money_list':[xxx_4,...],
                                                    'knife_quantities': xxx_5,
                                                    'knife_money': xxx_6}
                                    'actual_data':{'product_quantities':yyy_1, 
                                                    'product_money':yyy_2, 
                                                    'quantity_list': [yyy_3,...], 
                                                    'money_list':[yyy_4,...]
                                                    'knife_quantities': yyy_5,
                                                    'knife_money': yyy_6}
                                                    },
                                    các dữ liệu theo thời gian khác] }]
        '''
        
        # Khởi tạo một dict chính là dữ liệu của file báo cáo lượng dùng 036
        product_dict = {}

        # Lấy dữ liệu product_name (VẬT LIỆU - A1811036)
        product_dict['product_name'] = product_name

        # Set units mặc định là PC
        product_dict['units'] = 'PC'

        # Khai báo dữ liệu unit_prices
        product_dict['unit_prices'] = {}

        # Khởi tạo dữ liệu datetime_data là [] và một set list_tool_types để lưu danh sách các mã vật tư riêng biệt
        product_dict['datetime_data'] = []

        # Set chứa toàn bộ tool type của toàn bộ các mã công đơn sản xuất vật liệu (chạy từ date_start -> date_end)
        # Note: mỗi ngày chỉ chạy 1 mã công đơn 
        list_tool_types = set() 

        # Duyệt qua từng work_order để lấy danh sách các mã vật tư riêng biệt tooltype_list cũng như dữ liệu datetime_data 
        for work_order in list(work_order_infors.keys()):
            print("BĐ")
            # Lấy toàn bộ tool type của work order trong vòng lặp này
            work_order_tooltypes = []

            cursor.execute("select distinct c.ToolType from (select top(1) * from [KnifeCNCSystem].[dbo].[Work_order] where Workorder = '"+ work_order +"' order by ID desc) a, [KnifeCNCSystem].[dbo].[Machine] b, [KnifeCNCSystem].[dbo].[Bom] c where SUBSTRING(a.Productname, LEN(a.Productname) -  CHARINDEX('-',REVERSE(a.Productname)) + 2, LEN(a.Productname)) = b.DMC_Product and b.MC_Name = c.Machine_name") 
            tooltypes_temp = cursor.fetchall()

            for item in tooltypes_temp:
                work_order_tooltypes.append(item[0])

            # Cập nhật list_tool_types sau mỗi lần lặp
            list_tool_types.update(set(work_order_tooltypes))

            # Khởi tạo datetime_data_dict để lưu dữ liệu theo ngày
            datetime_data_dict = {}

            # Lấy work_order
            datetime_data_dict['work_order'] = work_order

            # Lấy dữ liệu datetime
            datetime_data_dict['datetime'] = work_order_infors[work_order]

            # Khởi tạo 2 key planned_data và actual_data với dữ liệu trống
            datetime_data_dict['planned_data'] = {}
            datetime_data_dict['actual_data'] = {}

            # LẤY DỮ LIỆU PLANNED_DATA
            # Khởi tạo quantity_list và money_list là []
            datetime_data_dict['planned_data']['quantity_list'] = {}
            datetime_data_dict['planned_data']['money_list'] = {}

            # Lấy dữ liệu sum_quantities từ datetime_data_dict['planned_data']
            cursor.execute("select distinct Workorder, ReleasedQTY from Work_order where Workorder = '"+ work_order +"'")
            setting_count_of_work_order = cursor.fetchall()

            if len(setting_count_of_work_order) > 0:
                work_order_temp_sc, quality = setting_count_of_work_order[0]
                datetime_data_dict['planned_data']['product_quantities'] = quality
                datetime_data_dict['planned_data']['product_money'] = float(quality * 10.83)

            # Lấy work_order_machine_details từ API 
            knife_workorder_details = get_knife_workorder_details(work_order)['data']

            # Lấy toàn bộ tool type plan của một work_order
            plan_tooltypes = [item['tool_type'] for item in knife_workorder_details]

            # Cập nhật list_tool_types sau mỗi lần lặp
            list_tool_types.update(set(plan_tooltypes))
            print("list(list_tool_types) 1", len(list(list_tool_types)))

            # Duyệt qua từng chi tiết setting_count đã được set trước đó để lấy được list_tool_types 
            # cũng như thuộc tính quantity_list của datetime_data_dict['planned_data']
            knife_quantities_plan = 0
            knife_money_plan = 0

            print("PLAN")
            for tool_type in work_order_tooltypes:
                # Khởi tạo temp_dict phục vụ cho việc lấy giá trị quantity_list của datetime_data_dict['planned_data']
                temp_dict = {}

                if tool_type in plan_tooltypes:
                    # Thêm dữ liệu cho temp_dict
                    for knife_workorder_row in knife_workorder_details:
                        if knife_workorder_row['tool_type'] == tool_type:
                            temp_dict[tool_type] = knife_workorder_row['num_of_knifes']
                    
                    # Thêm dữ liệu quantity_list và money_list
                    knife_quantities_plan += temp_dict[tool_type]
                    datetime_data_dict['planned_data']['quantity_list'][tool_type] = temp_dict[tool_type]

                    if list(temp_dict.keys())[0] not in ['FGBD01-4EN-4.02X0.2RX70L', 'FMBN-D10X38']:
                        knife_money_plan += temp_dict[tool_type] * unit_prices_by_tooltype[list(temp_dict.keys())[0]]
                        datetime_data_dict['planned_data']['money_list'][tool_type] = temp_dict[tool_type] * unit_prices_by_tooltype[tool_type]
                    else:
                        knife_money_plan += temp_dict[tool_type] * 1000
                        datetime_data_dict['planned_data']['money_list'][tool_type] = temp_dict[tool_type] * 1000
                else:
                    datetime_data_dict['planned_data']['quantity_list'][tool_type] = 0
                    datetime_data_dict['planned_data']['money_list'][tool_type] = 0

            # Gán giá trị cho product_quantities và product_money của planned_data
            datetime_data_dict['planned_data']['knife_quantities'] = knife_quantities_plan
            datetime_data_dict['planned_data']['knife_money'] = knife_money_plan

            # LẤY DỮ LIỆU PLANNED_DATA

            # Lấy dữ liệu product_money
            # datetime_data_dict['actual_data']['product_money'] = datetime_data_dict['actual_data']['product_quantities'] * 10.83
            datetime_data_dict['actual_data']['product_quantities'] = 0
            datetime_data_dict['actual_data']['product_money'] = 0

            # Lấy thời gian bắt đầu và thời gian kết thúc của mã công đơn
            cursor.execute("select Productname, Time_Start, Time_Close from [KnifeCNCSystem].[dbo].[Work_order] where Workorder = '"+ work_order +"' and Status != 0")
            time_details = cursor.fetchone()

            if time_details is not None and len(time_details) > 0:
                try:
                    conn_temp = pyodbc.connect('Driver={SQL Server}; Server=192.168.8.57; uid=sa; pwd=1234; Database=GC; Trusted_Connection=No;',timeout=1)
                    cursor_temp = conn_temp.cursor()

                    if time_details[2] is None:
                        if '_X5' in work_order:
                            print("select count(*) from [GC].[dbo].[CNC] where TimeoutCNC2 is not NULL and TimeoutCNC2 > '"+ time_details[1].strftime('%Y-%m-%d %H:%M:%S') +"' and TimeoutCNC2 <= '"+ datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S') +"' and Name_product = '"+ time_details[0].split('-')[-1] +"'")
                            cursor_temp.execute("select count(*) from [GC].[dbo].[CNC] where TimeoutCNC2 is not NULL and TimeoutCNC2 > '"+ time_details[1].strftime('%Y-%m-%d %H:%M:%S') +"' and TimeoutCNC2 <= '"+ datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S') +"' and Name_product = '"+ time_details[0].split('-')[-1] +"'")
                            datetime_data_dict['actual_data']['product_quantities'] = cursor_temp.fetchone()[0]
                            datetime_data_dict['actual_data']['product_money'] = datetime_data_dict['actual_data']['product_quantities'] * 10.83
                        else:
                            cursor_temp.execute("select count(*) from [GC].[dbo].[Data036] where Time_finish is not NULL and Time_finish > '"+ time_details[1].strftime('%Y-%m-%d %H:%M:%S') +"' and Time_finish <= '"+ datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S') +"' and Product_type = '"+ time_details[0].split('-')[-1] +"'")
                            datetime_data_dict['actual_data']['product_quantities'] = cursor_temp.fetchone()[0]
                            datetime_data_dict['actual_data']['product_money'] = datetime_data_dict['actual_data']['product_quantities'] * 10.83
                    else:
                        if '_X5' in work_order:
                            print("select count(*) from [GC].[dbo].[CNC] where TimeoutCNC2 is not NULL and TimeoutCNC2 > '"+ time_details[1].strftime('%Y-%m-%d %H:%M:%S') +"' and TimeoutCNC2 <= '"+ time_details[2].strftime('%Y-%m-%d %H:%M:%S') +"' and Name_product = '"+ time_details[0].split('-')[-1] +"'")
                            cursor_temp.execute("select count(*) from [GC].[dbo].[CNC] where TimeoutCNC2 is not NULL and TimeoutCNC2 > '"+ time_details[1].strftime('%Y-%m-%d %H:%M:%S') +"' and TimeoutCNC2 <= '"+ time_details[2].strftime('%Y-%m-%d %H:%M:%S') +"' and Name_product = '"+ time_details[0].split('-')[-1] +"'")
                            datetime_data_dict['actual_data']['product_quantities'] = cursor_temp.fetchone()[0]
                            datetime_data_dict['actual_data']['product_money'] = datetime_data_dict['actual_data']['product_quantities'] * 10.83
                        else:
                            cursor_temp.execute("select count(*) from [GC].[dbo].[Data036] where Time_finish is not NULL and Time_finish > '"+ time_details[1].strftime('%Y-%m-%d %H:%M:%S') +"' and Time_finish <= '"+ time_details[2].strftime('%Y-%m-%d %H:%M:%S') +"' and Product_type = '"+ time_details[0].split('-')[-1] +"'")
                            datetime_data_dict['actual_data']['product_quantities'] = cursor_temp.fetchone()[0]
                            datetime_data_dict['actual_data']['product_money'] = datetime_data_dict['actual_data']['product_quantities'] * 10.83

                    cursor_temp.close()
                    conn_temp.close()
                except Exception as e:
                    ret = {
                        'status':False,
                        'message': str(e)
                    }
                    Systemp_log(traceback.format_exc(), "tinh_tien").append_new_line()
                    return jsonify(ret),500

            # Khởi tạo quantity_list và money_list là []
            datetime_data_dict['actual_data']['quantity_list'] = {}
            datetime_data_dict['actual_data']['money_list'] = {}
            
            # Khai báo dict chứa số lượng dao dùng thực tế của công đơn
            actual_quantity_dict = {}

            # Lấy số lượng dao thực tế dùng từ bảng CNCtool_history
            cursor.execute("select ToolType, count(*) from CNCtool_history where Work_order = '"+work_order+"' group by ToolType")
            actual_quantity = cursor.fetchall()
            
            actual_tooltypes = []
            if actual_quantity is not None and len(actual_quantity) > 0:
                for item in actual_quantity:
                    actual_tooltypes.append(item[0])
                    actual_quantity_dict[item[0]] = item[1]

            knife_quantities_actual = 0
            knife_money_actual = 0

            # Cập nhật list_tool_types với actual_tooltypes_temp sau mỗi lần lặp
            list_tool_types.update(set(actual_tooltypes))
            print("list(list_tool_types) 2", len(list(list_tool_types)))

            print("ACTUAL")
            for idx, tool_type_1 in enumerate(work_order_tooltypes):
                print(idx)
                if tool_type_1 in actual_tooltypes:
                    knife_quantities_actual += actual_quantity_dict[tool_type_1]
                    datetime_data_dict['actual_data']['quantity_list'][tool_type_1] = actual_quantity_dict[tool_type_1]

                    if tool_type_1 not in ['WNMX060308-SR LP1080', 'FGBD01-4EN-4.02X0.2RX70L', 'FMBN-D10X38']:
                        knife_money_actual += actual_quantity_dict[tool_type_1] * unit_prices_by_tooltype[tool_type_1]
                        datetime_data_dict['actual_data']['money_list'][tool_type_1] = actual_quantity_dict[tool_type_1] * unit_prices_by_tooltype[tool_type_1]
                    else:
                        knife_money_actual += actual_quantity_dict[tool_type_1] * 1000
                        datetime_data_dict['actual_data']['money_list'][tool_type_1] = actual_quantity_dict[tool_type_1] * 1000
                else:
                    datetime_data_dict['actual_data']['quantity_list'][tool_type_1] = 0
                    datetime_data_dict['actual_data']['money_list'][tool_type_1] = 0

                if tool_type_1 not in datetime_data_dict['planned_data']['quantity_list']:
                    print("Vô")
                    datetime_data_dict['planned_data']['quantity_list'][tool_type_1] = 0
                    datetime_data_dict['planned_data']['money_list'][tool_type_1] = 0

            print("plan_tooltypes", len(datetime_data_dict['planned_data']['quantity_list']))
            print("actual_tooltypes", len(datetime_data_dict['actual_data']['quantity_list']))
            print("list(list_tool_types)", len(list(list_tool_types)))

            # Gán giá trị cho product_quantities và product_money của actual_data
            datetime_data_dict['actual_data']['knife_quantities'] = knife_quantities_actual
            datetime_data_dict['actual_data']['knife_money'] = knife_money_actual                

            # Append dữ liệu theo ngày
            product_dict['datetime_data'].append(datetime_data_dict)
        
        # Lấy dữ liệu tooltype_list
        product_dict['tooltype_list'] = list(list_tool_types)

        # Set specifications mặc định là D20xT6xR0.45xD12
        product_dict['specifications'] = {}
        for tooltype_1 in list(list_tool_types):
            product_dict['specifications'][tooltype_1] = 'D20xT6xR0.45xD12'

        for tooltype in list_tool_types:
            if tooltype not in ['WNMX060308-SR LP1080', 'FGBD01-4EN-4.02X0.2RX70L', 'FMBN-D10X38']:
                product_dict['unit_prices'][tooltype] = unit_prices_by_tooltype[tooltype]
            else:
                product_dict['unit_prices'][tooltype] = 1000
            
        # Gán dữ liệu sau cùng cho ret['data]
        ret['data'] = product_dict

        cursor.close()
        return jsonify(ret)
    
    except Exception as e:
        ret = {
            'status':False,
            'message': str(e)
        }
        Systemp_log(traceback.format_exc(), "tooltype_details_by_dmcproduct").append_new_line()
        return jsonify(ret),500

# Lấy danh sách tất cả product
@tool_infors.post('/product_names') 
@swag_from('../docs/tool_infors/get_product_names.yaml')
def get_product_names():
    try:
        # Tạo cusor để kết nối với database
        conn = get_db_connection()
        cursor = conn.cursor()

        # Lấy dữ liệu datetime_start và datetime_end
        datetime_start = request.json['datetime-start']
        datetime_end = request.json['datetime_end']

        cursor.execute("select distinct (Productname) from [KnifeCNCSystem].[dbo].[Work_order] where '"+datetime_start+"' < Time_Start and Time_Close < '"+datetime_end+"'")
        product_name_list = cursor.fetchall()

        # If data from query is empty
        if product_name_list == None:
            ret = {
                'status':False,
                'message':'Not exist product during this time period!'
            }
            return jsonify(ret), HTTP_400_BAD_REQUEST

        # Elif data from query is not empty
        ret = {
                'status':True,
                'message':'Get list product name successfully!',
                'data':[]
            }
        
        if len(product_name_list) == 0:
            ret['data'] = None                  
            return jsonify(ret), HTTP_200_OK
    

        for item in product_name_list:
            file_name = item
            ret["data"].append(file_name[0])
        
        return jsonify(ret), HTTP_200_OK
    except Exception as e:
        ret = {
            'status':False,
            'message': str(e)
        }
        Systemp_log(traceback.format_exc(), "product_name_list").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

@tool_infors.post('/import_data')
@swag_from('../docs/tool_infors/import_data.yaml')
def import_data_by_file(role, permissions):
    try:
        # Create connection
        conn = get_db_connection()
        cursor = conn.cursor()

        # Check xem có phải Manager không?
        if role < 100:
            ret = {
                'status':False,
                'message':'Sorry, permission denied!'
            }
            return jsonify(ret), HTTP_403_FORBIDDEN
        
        # Check xem có permission không?
        id_permission = CNC_ASSESSMENT_IMPORT_DATA
        binary_number = bin(int(permissions, 16))[2:]

        cursor.execute("select count(*) from [KnifeCNCSystem].[dbo].[Permission_Name]")
        num_permissions = cursor.fetchone()

        binary_number = binary_number.zfill(num_permissions[0])
        permission_value = binary_number[-id_permission]

        if not int(permission_value):
            ret = {
                'status':False,
                'message':'Sorry, your role does not have this permission!'
            }
            return jsonify(ret), HTTP_403_FORBIDDEN

        # Kiểm tra xem 'data' có nằm trong list files không
        if 'data' not in request.files:
            ret = {
                'status': False,
                'message': 'No file part'
            }
            return jsonify(ret), HTTP_400_BAD_REQUEST

        # Lấy file storage object
        uploaded_file = request.files['data']

        # Lấy file_name
        file_name = uploaded_file.filename

        # Check xem tên file có hợp lệ không? Nếu hợp lệ thì sẽ lấy mã máy + mã sản phẩm
        if len(file_name.split('.')[0].split('_')) == 2:
            # Tên máy
            machine_name = file_name.split('.')[0].split('_')[0]

            # Mã sản phẩm
            product_name = file_name.split('.')[0].split('_')[1]
        else:
            ret = {
                'status': False,
                'message': 'The file name is not in the correct format!'
            }
            return jsonify(ret), HTTP_400_BAD_REQUEST

        # Nếu all_records được truy vấn thành công
        ret = {
            'status': True,
            'message': 'Import data from file name successfully!'
        }

        # Lấy Version hiện tại của machine_name & product_name
        # -> nếu chưa có thì là thêm mới (Version = 1), nếu có rồi thì Version = Version hiện tại + 1
        cursor.execute("select distinct(Version) from Assessment_Tool_Parameters where Machine = '" +
                       machine_name + "' and Product = '" + product_name + "' order by Version desc")
        id_version_value = cursor.fetchone()
        
        if id_version_value is not None:
            id_version = "{:.2f}".format(float("{:.2f}".format(
                float(id_version_value[0].split('.')[0]))) + 1.00)
        else:
            id_version = '1.00'

        # Xóa dữ liệu cũ trong bảng Assessment_Tool_Parameters
        cursor.execute("delete from Assessment_Tool_Parameters where Machine = '" +
                       machine_name + "' and Product = '" + product_name + "'")

        # Lưu dữ liệu vô bảng Assessment_Tool_Parameters
        cursor.execute("insert into Assessment_Tool_Parameters(Machine, Product, Version) values ('" +
                       machine_name + "', '" + product_name + "', '" + str(id_version) + "')")

        # Lấy các giá trị còn lại để lưu vô bảng Assessment_Tool_Historical
        # Lấy Version cao nhất của machine_name & product_name để biết Version cần điền tiếp theo cho bảng Assessment_Tool_Historical
        cursor.execute("select top(1) Version from Assessment_Tool_Historical where Machine = '" +
                       machine_name + "' and Product = '" + product_name + "' order by Version desc")
        now_version_value = cursor.fetchone()

        now_version = '1.00'
        if now_version_value is not None:
            now_version = "{:.2f}".format(float("{:.2f}".format(
                float(id_version_value[0].split('.')[0]))) + 1.00)

        # Lấy ngày giờ hiện tại
        time_update = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        # Lấy dữ liệu từ file
        file_data = pd.read_excel(uploaded_file)

        # Duyệt qua từng dòng của dataframe để lấy dữ liệu
        # Khởi tạo 2 biến (tool_holder là stt dao, tool_holder_dict là thông tin limit của từng dao)
        tool_holder = 0
        tool_holder_temp = 0
        tool_limit = {}

        for idx, row in file_data.iterrows():
            print("******")
            print(row.iloc[3])
            print(isinstance(row.iloc[3], float))
            if isinstance(row.iloc[3], float):

                # lấy tool_holder của dòng hiện tại
                if not isNaN(row.iloc[1]):
                    tool_holder_temp = int(row.iloc[1][1:])

                # Lấy tool_position
                tool_position = row.iloc[2]

                # check xem tool_hodler có thay đổi không, nếu thay đổi
                if tool_holder_temp != tool_holder:
                    # kiểm tra xem tool_holder khác 0 ko, nếu khác 0 thì lưu dữ liệu cũ vô
                    if tool_holder != 0:
                        # lưu dữ liệu vô bảng Assessment_Tool_Historical

                        # in bộ dữ liệu ra check trước khi lưu
                        print("=============")
                        print((time_update, "Test User", machine_name,
                              product_name, tool_holder, tool_limit, now_version))

                        # lưu dữ liệu
                        cursor.execute(
                            '''INSERT INTO Assessment_Tool_Historical VALUES (?,?,?,?,?,?,?) ''',
                            time_update, 
                            "Test User",
                            machine_name,
                            product_name,
                            tool_holder,
                            str(tool_limit),
                            str(now_version)
                        )

                        cursor.commit()

                    # sau khi lưu mới reset lại
                    tool_holder = tool_holder_temp
                    tool_limit = {}

                    # thêm dữ liệu tool_position của dòng hiện tại
                    tool_limit[tool_position] = str(
                        row.iloc[3]) + "-" + str(row.iloc[4])
                else:
                    # thêm dữ liệu tool_position của dòng hiện tại
                    tool_limit[tool_position] = str(
                        row.iloc[3]) + "-" + str(row.iloc[4])

                print(tool_limit)
                
            if idx == len(file_data) - 1:
                cursor.execute(
                    '''INSERT INTO Assessment_Tool_Historical VALUES (?,?,?,?,?,?,?) ''',
                    time_update,
                    "Test User",
                    machine_name,
                    product_name,
                    tool_holder,
                    str(tool_limit),
                    str(now_version)
                )

                cursor.commit()

        return jsonify(ret), HTTP_200_OK
    except Exception as e:
        ret = {
            'status': False,
            'message': str(e)
        }
        Systemp_log(traceback.format_exc(), "import_tool_data_by_file").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()
    
# GET
# API lấy thông tin limit các toàn bộ các tool_holder -> để người quản lý có thể chỉnh sửa
@tool_infors.get("/tool_limits/<string:machine_name>")
@swag_from("../docs/tool_infors/tool_limit_detail.yaml")
def get_tool_limit_detail(role, permissions, machine_name):
    try:
        # Create connection
        conn = get_db_connection()
        cursor = conn.cursor()

        # Check xem có phải Manager không?
        if role < 100:
            ret = {
                'status':False,
                'message':'Sorry, permission denied!'
            }
            return jsonify(ret), HTTP_403_FORBIDDEN
        
        # Check xem có permission không?
        id_permission = CNC_ASSESSMENT_VIEW
        binary_number = bin(int(permissions, 16))[2:]

        cursor.execute("select count(*) from [KnifeCNCSystem].[dbo].[Permission_Name]")
        num_permissions = cursor.fetchone()

        binary_number = binary_number.zfill(num_permissions[0])
        permission_value = binary_number[-id_permission]

        if not int(permission_value):
            ret = {
                'status':False,
                'message':'Sorry, your role does not have this permission!'
            }
            return jsonify(ret), HTTP_403_FORBIDDEN

        # Lấy thông tin chi tiết {'machine': x, 'count_setting': y} của tất cả các máy
        cursor.execute("with x as (select b.Machine, b.Product, b.ToolHolder, b.Limit from Assessment_Tool_Historical b where b.Machine = '"+ machine_name +"' and b.Version = (select a.Version from Assessment_Tool_Parameters a where a.Machine = '"+machine_name+"')), y as (select ToolHolder, Value, Result from Assessment_Tool_Data where Machine = '"+machine_name+"' and TimeCheck = (select top(1) TimeCheck from Assessment_Tool_Data order by TimeCheck desc)) select x.*, y.Value as Current_Value, y.Result from x left join y on x.ToolHolder = y.ToolHolder")
        tool_limit_records = cursor.fetchall()

        # If data from query is empty
        if tool_limit_records == None:
            ret = {
                'status': False,
                'message': 'Not Exist Data'
            }
            return jsonify(ret), HTTP_400_BAD_REQUEST

        # Nếu có dữ liệu thì tiếp tục xử lý
        ret = {
            'status': True,
            'message': 'Get tool limit detail successfully!',
            'data': {}
        }

        # tạo một biến để check kết quả tổng NG hay OK
        check_NG = False
        
        tool_limit_list = []
        tool_holder_list = []  # lấy ra các con dao có thực hiện thẩm định trong máy này

        check_NULL = True
        for item in tool_limit_records:
            tool_holder_list.append(item[2])
            tool_limit_dict = {'tool-holder': item[2], 'tool-limits': [], 'result': item[5]}

            # duyệt qua từng dict Limit, Current_Value để lấy ra dữ liệu thẩm định và dữ liệu nhập gần nhất tại từng vị trí
            position_limit_dict = ast.literal_eval(item[3])
            position_current_dict = None
            if item[4] != None:
                position_current_dict = ast.literal_eval(item[4])

                for position_limit, position_current in zip(position_limit_dict.items(), position_current_dict.items()):
                    if position_current[1].split('-')[1] == 'NG':
                        check_NULL = False
                        check_NG = True
                    elif position_current[1].split('-')[1] is None or position_current[1].split('-')[1] == 'OK':
                        check_NULL = False
                    tool_limit_dict['tool-limits'].append({'position': str(int(position_limit[0])), 'min': position_limit[1].split(
                        '-')[0], 'max': position_limit[1].split('-')[1], 'current': position_current[1].split('-')[0], 
                        'result': position_current[1].split('-')[1]})
            else:
                for position_limit in position_limit_dict.items():
                    tool_limit_dict['tool-limits'].append({'position': str(int(position_limit[0])), 'min': position_limit[1].split(
                        '-')[0], 'max': position_limit[1].split('-')[1], 'current': None, 'result': None})

            tool_limit_list.append(tool_limit_dict)

        ret['data']['details'] = tool_limit_list
        ret['data']['final-result'] = None if check_NULL else ('NG' if check_NG else 'OK')

        count_NULL = 0
        # duyệt qua tool_holder_list xem dao nào không thực hiện thẩm định thì chỉ định tool_limits là None
        for tool_holder_num in range(24):
            if tool_holder_num + 1 not in tool_holder_list:
                count_NULL += 1
                ret['data']['details'].append(
                    {'tool-holder': tool_holder_num + 1, 'tool-limits': None})

        if count_NULL == 24:
            ret['data']['final-result'] = None
        # sắp xếp
        ret['data']['details'].sort(key=lambda item: item['tool-holder'], reverse=False)

        return jsonify(ret), HTTP_200_OK
    except Exception as e:
        print("Vô")
        ret = {
            'status': False,
            'message': str(e)
        }
        Systemp_log(traceback.format_exc(), "tool_limit_detail").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()
    
# UPDATE
# API update các thông tin khi người quản lý chỉnh sửa -> lúc này không + 1 cho version nữa mà chỉ + 0.1 thôi
# api lưu dữ liệu machine + knife_details
@tool_infors.post('/tool_limits/<string:machine_code>')
@swag_from('../docs/tool_infors/update_tool_limit_data.yaml')
@token_required_and_permissions
def update_tool_limit_data(role, permissions, machine_code):
    try:
        # Create connection
        conn = get_db_connection()
        cursor = conn.cursor()

        # Check xem có phải Manager không?
        if role < 100:
            ret = {
                'status':False,
                'message':'Sorry, permission denied!'
            }
            return jsonify(ret), HTTP_403_FORBIDDEN
        
        # Check xem có permission không?
        id_permission = CNC_ASSESSMENT_SAVE_DATA
        binary_number = bin(int(permissions, 16))[2:]

        cursor.execute("select count(*) from [KnifeCNCSystem].[dbo].[Permission_Name]")
        num_permissions = cursor.fetchone()

        binary_number = binary_number.zfill(num_permissions[0])
        permission_value = binary_number[-id_permission]

        if not int(permission_value):
            ret = {
                'status':False,
                'message':'Sorry, your role does not have this permission!'
            }
            return jsonify(ret), HTTP_403_FORBIDDEN
        
        tool_limit_data = request.json['data']
        # cấu trúc dữ liệu đầu vào dạng: {'tool_holder': xxxxxx, 'tool_limits': [{'position': xxxxxx, 'min': xxxxxx, 'max': xxxxxx}]}
        
        # thời gian lưu machine setting count
        time_update = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        # in thử dữ liệu
        print(tool_limit_data)

        # cập nhật version của bảng Assessment_Tool_Parameters
        cursor.execute("select Version, Product from Assessment_Tool_Parameters where Machine = '"+ machine_code +"'")
        now_version = cursor.fetchone() # x = (a, ), x[0]

        # lay product
        product_code = now_version[1]

        # lay version hien tai
        now_version = float("{:.2f}".format(float(now_version[0]))) + 0.01

        cursor.execute("update Assessment_Tool_Parameters set Version = ? where Machine = '"+ machine_code +"' and Product = '"+ product_code +"'",now_version)

        # Nếu có dữ liệu thì tiếp tục xử lý
        ret = {
                'status':True,
                'message':'Update tool limit successfully!'
            }

        # lưu setting count cho từng machine
        for tool_limit in tool_limit_data:
            # lấy dữ liệu dao cụ thể cho từng machine
            print(tool_limit)

            # cấu trúc dữ liệu đầu vào dạng: {'tool_holder': xxxxxx, 'tool_limits': [{'position': xxxxxx, 'min': xxxxxx, 'max': xxxxxx}]}
            print(type(tool_limit))

            # ghép dữ liệu limit lại
            limit_data_temp = tool_limit['tool-limits']
            print(limit_data_temp)
            limit_dict = {} # lưu dữ liệu limit của từng dao

            for temp_limit in limit_data_temp:
                limit_dict[float(temp_limit['position'])] = temp_limit['min'] + '-' + temp_limit['max']

            print((time_update, 'User Update', machine_code, product_code, tool_limit['tool-holder'], str(limit_dict), now_version))

            cursor.execute("insert into Assessment_Tool_Historical values (?,?,?,?,?,?,?)",
                           time_update,
                           'User Update',
                           machine_code,
                           product_code,
                           tool_limit['tool-holder'],
                           str(limit_dict),
                           now_version)
            conn.commit()

        return jsonify(ret), HTTP_200_OK
    except Exception as e:
        ret = {
            'status':False,
            'message':'Update data failed!'
        }
        Systemp_log(traceback.format_exc(), "update_tool_limit_data").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

@tool_infors.post('/tool_limits/save')
@swag_from('../docs/tool_infors/save_result_tool_limit.yaml')
@token_required_and_permissions
def save_result_tool_limit(role, permissions):
    try:
        # Create connection
        conn = get_db_connection()
        cursor = conn.cursor()

        # Check xem có phải Manager không?
        if role < 100:
            ret = {
                'status':False,
                'message':'Sorry, permission denied!'
            }
            return jsonify(ret), HTTP_403_FORBIDDEN
        
        # Check xem có permission không?
        id_permission = CNC_ASSESSMENT_SAVE_DATA
        binary_number = bin(int(permissions, 16))[2:]

        cursor.execute("select count(*) from [KnifeCNCSystem].[dbo].[Permission_Name]")
        num_permissions = cursor.fetchone()

        binary_number = binary_number.zfill(num_permissions[0])
        permission_value = binary_number[-id_permission]

        if not int(permission_value):
            ret = {
                'status':False,
                'message':'Sorry, your role does not have this permission!'
            }
            return jsonify(ret), HTTP_403_FORBIDDEN
        
        data = request.json
        # cấu trúc dữ liệu đầu vào dạng: 
        '''
            {   "machine": "MMMMM",
                "time_check": "yyyy-MM-dd HH:mm:ss.fff",
                "assessment_data": [
                    {
                        "tool_limits": [
                            {
                                "result": "xxxx",
                                "position": "xxxx",
                                "current": "xxxx"
                            }
                        ],
                        "result": "xxxx",
                        "tool_holder": xxxx
                    },
                    {
                        "tool_limits": [
                            {
                                "result": "yyyy",
                                "position": "yyyy",
                                "current": "yyyy"
                            },
                            {
                                "result": "yyyy",
                                "position": "yyyy",
                                "current": "yyyy"
                            }
                        ],
                        "result": "yyyy",
                        "tool_holder": yyyy
                    }
                ]
            }
        '''
        
        # in thử dữ liệu
        print(data)

        # lấy dữ liệu machine và time_check
        machine = data['machine']
        time_check = data['time-check']

        # từ machine lấy product, version
        cursor.execute("select Product, [Version] from [KnifeCNCSystem].[dbo].[Assessment_Tool_Parameters] where Machine = '"+ machine +"'")
        assessment_infors = cursor.fetchone()

        product = ""
        version = ""
        # lấy product và version từ machine
        if len(assessment_infors) == 2:
            product = assessment_infors[0]
            version = assessment_infors[1]

        # check xem kết quả của các kết quả của mỗi dao có ít nhất 1 cái NG hay không
        check_NG = False
        for item in data['assessment-data']:
            if item['result'] == 'NG':
                check_NG = True
                break

        # lưu dữ liệu cho từng Tool Holder
        for item in data['assessment-data']:
            # lấy dữ liệu tool_holder (stt dao), result (kết quả của một dao)
            tool_holder = item['tool-holder']
            tool_holder_result = item['result']

            # Ghép dữ liệu của các position trong từng Tool Holder
            position_data = item['tool-limits']

            data_dict = {}

            for temp in position_data:
                data_dict[float(temp['position'])] = temp['current'] + '-' + temp['result']

            cursor.execute("insert into Assessment_Tool_Data values (?,?,?,?,?,?,?)",
                           time_check,
                           machine if check_NG else machine + '-Old',
                           product,
                           tool_holder,
                           str(data_dict),                           
                           tool_holder_result,
                           version)
            
            conn.commit()

        # Nếu có dữ liệu thì tiếp tục xử lý
        ret = {
            'status':True,
            'message':'Save tool limit result successfully!',
            'data': 'NG' if check_NG else 'OK'
        }

        return jsonify(ret), HTTP_200_OK
    except Exception as e:
        ret = {
            'status':False,
            'message':'Save data failed!',
            'error': e
        }
        Systemp_log(traceback.format_exc(), "save_result_tool_limit").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

# SAVE    
@tool_infors.post('/unlock_confirm')
@swag_from('../docs/tool_infors/save_unlock_confirm.yaml')
@token_required_and_permissions
def save_unlock_confirm(role, permissions):
    try:
        # Create connection
        conn = get_db_connection()
        cursor = conn.cursor()

        # Check xem có phải Manager không?
        if role < 100:
            ret = {
                'status':False,
                'message':'Sorry, permission denied!'
            }
            return jsonify(ret), HTTP_403_FORBIDDEN
        
        # Check xem có permission không?
        id_permission = CNC_MANAGER_UNLOCK_GC
        binary_number = bin(int(permissions, 16))[2:]

        cursor.execute("select count(*) from [KnifeCNCSystem].[dbo].[Permission_Name]")
        num_permissions = cursor.fetchone()

        binary_number = binary_number.zfill(num_permissions[0])
        permission_value = binary_number[-id_permission]

        if not int(permission_value):
            ret = {
                'status':False,
                'message':'Sorry, your role does not have this permission!'
            }
            return jsonify(ret), HTTP_403_FORBIDDEN

        # cấu trúc dữ liệu đầu vào dạng: 
        '''
            {   "datetime": "yyyy-MM-dd HH:mm:ss.fff",
                "user_change": "MMMMMM",
                "machine": "MMMMMM",
                "note": "MMMMM"
            }
        '''

        # Lấy dữ liệu machine và time_check
        datetime_confirm = request.json['datetime']
        user_change = request.json['user-change']
        machine = request.json['machine']
        reason = request.json['note']

        # từ machine lấy product, version
        cursor.execute("insert into [KnifeCNCSystem].[dbo].[Assessment_Tool_Manager_Confirm] values ('"+ datetime_confirm +"', '"+ user_change +"', '"+ machine +"', '"+ reason +"')")
        cursor.commit()

        # update dữ liệu trong bảng [KnifeCNCSystem].[dbo].[Assessment_Tool_Data] từ machine --> machine + '-Old'
        cursor.execute("update [KnifeCNCSystem].[dbo].[Assessment_Tool_Data] set Machine = '"+ f"{machine}-Old" +"' where Machine = '"+ machine +"'")
        cursor.commit()

        # Nếu có dữ liệu thì tiếp tục xử lý
        ret = {
            'status':True,
            'message':'Save unlock confirm data successfully!'
        }

        return jsonify(ret), HTTP_200_OK
    except Exception as e:
        ret = {
            'status':False,
            'message':'Save data failed!',
            'error': e
        }
        Systemp_log(traceback.format_exc(), "save_unlock_confirm").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

@tool_infors.post('/receipt/download')
@swag_from('../docs/tool_infors/download_receipt.yaml')
@token_required_and_permissions
def download_knife_workorder_details(role, permissions):
    try:
        # Create connection
        conn = get_db_connection()
        cursor = conn.cursor()

        # Lấy dữ liệu từ client
        data = request.json['data']

        # Check xem có phải Manager không?
        if role < 100:
            ret = {
                'status':False,
                'message':'Sorry, permission denied!'
            }
            return jsonify(ret), HTTP_403_FORBIDDEN
        
        # Check xem có permission không?
        id_permission = CNC_SPECIFICATIONS_RECEIPT_DOWNLOAD
        binary_number = bin(int(permissions, 16))[2:]

        cursor.execute("select count(*) from [KnifeCNCSystem].[dbo].[Permission_Name]")
        num_permissions = cursor.fetchone()

        binary_number = binary_number.zfill(num_permissions[0])
        permission_value = binary_number[-id_permission]

        if not int(permission_value):
            ret = {
                'status':False,
                'message':'Sorry, your role does not have this permission!'
            }
            return jsonify(ret), HTTP_403_FORBIDDEN

        # Tạo một Workbook mới và chọn sheet active
        wb = openpyxl.Workbook()
        ws = wb.active

        # Font and fill styles
        header_font = Font(bold=True, color="FFFFFF")
        header_fill = PatternFill("solid", fgColor="4F81BD")
        title_font = Font(size=20, bold=True, color="0000FF")
        subtitle_font = Font(size=14, bold=True, color="00B050")

        # Thiết lập dữ liệu tiêu đề và định dạng merge
        ws.merge_cells('A1:B4')
        ws['A1'] = data['product_name']
        ws['A1'].font = Font(size=14, bold=True, color="0000FF")  # Màu chữ xanh dương, kích thước 14, chữ đậm
        ws['A1'].alignment = Alignment(horizontal="center", vertical="center")

        ws['A5'] = "MÃ VẬT TƯ"
        ws['B5'] = "QUY CÁCH"

        ws['C1'] = "ĐƠN GIÁ"
        ws.merge_cells('C1:C5')

        ws['D1'] = "UNIT"
        ws.merge_cells('D1:D5')

        # Định dạng căn giữa cho các ô đã merge
        align_center = Alignment(horizontal="center", vertical="center")
        for row in ws.iter_rows(min_row=1, max_row=5, min_col=1, max_col=8):
            for cell in row:
                cell.alignment = align_center

        # Định dạng border và font đậm cho tiêu đề
        thin_border = Border(left=Side(style='thin'), 
                             right=Side(style='thin'), 
                             top=Side(style='thin'), 
                             bottom=Side(style='thin'))
        bold_font = Font(bold=True)

        # Áp dụng định dạng cho các tiêu đề
        for row in ws.iter_rows(min_row=1, max_row=5, min_col=1, max_col=8):
            for cell in row:
                cell.border = thin_border
                cell.font = bold_font

        # Get all records from data to insert into excel file 
        all_records = {}

        # Thêm các dòng tính các thông số tổng hợp
        extra_1 = ["", "", "", "TOTAL"]
        extra_2 = ["", "", "", "USD / PCS"]
        extra_3 = ["", "", "", ""]

        for item in data['tooltype_list']:
            all_records[item] = [item]

        for specifications in data['specifications'].items():
            all_records[specifications[0]].append(specifications[1])

        for unit_price in data['unit_prices'].items():
            all_records[unit_price[0]].extend([unit_price[1], "PC"])

        for datetime_data in data['datetime_data']:
            # Lấy dữ liệu actual
            actual_data = datetime_data['actual_data']

            for quantity_value in actual_data['quantity_list'].items():
                all_records[quantity_value[0]].append(quantity_value[1])

            for money_value in actual_data['money_list'].items():
                all_records[money_value[0]].append(quantity_value[1])

            # Lấy dữ liệu planned
            planned_data = datetime_data['planned_data']
            for quantity_value_1 in planned_data['quantity_list'].items():
                all_records[quantity_value_1[0]].append(quantity_value_1[1])

            for money_value_1 in planned_data['money_list'].items():
                all_records[money_value_1[0]].append(quantity_value_1[1])
            
            extra_1.extend(["", f"{datetime_data['planned_data']['knife_money']:.3f}", "", f"{datetime_data['actual_data']['knife_money']:.3f}"])
            extra_2.extend(["", f"{datetime_data['planned_data']['knife_money']/datetime_data['planned_data']['product_quantities']:.3f}", "", f"{datetime_data['actual_data']['knife_money']/datetime_data['actual_data']['product_quantities']:.3f}"])
            extra_3.extend(["", f"{datetime_data['planned_data']['knife_money']/datetime_data['planned_data']['product_money']:.3f}", "", f"{datetime_data['actual_data']['knife_money']/datetime_data['actual_data']['product_money']:.3f}"])
        
        sum_records = list(all_records.values())
        sum_records.extend([extra_1, extra_2, extra_3])

        # Thêm các dòng dữ liệu vào sheet và định dạng
        start_row = 6  # Bắt đầu từ dòng thứ 6
        for row_index, row in enumerate(sum_records, start=start_row):
            ws.append(row)
            for col_index, _ in enumerate(row, start=1):
                cell = ws.cell(row=row_index, column=col_index)
                cell.alignment = align_center
                cell.border = thin_border

        # Lặp lại các tiêu đề từ cột E-H n lần
        for i, temp_data in enumerate(data['datetime_data']):
            start_col = 5 + 4 * i
            ws.merge_cells(start_row=1, start_column=start_col, end_row=1, end_column=start_col + 3)
            ws.cell(row=1, column=start_col).value = temp_data['datetime']

            ws.merge_cells(start_row=2, start_column=start_col, end_row=2, end_column=start_col + 1)
            ws.cell(row=2, column=start_col).value = "SL KẾ HOẠCH"
            
            ws.merge_cells(start_row=2, start_column=start_col + 2, end_row=2, end_column=start_col + 3)
            ws.cell(row=2, column=start_col + 2).value = "SL THỰC TẾ"
            
            ws.merge_cells(start_row=3, start_column=start_col, end_row=3, end_column=start_col + 1)
            ws.cell(row=3, column=start_col).value = temp_data['planned_data']['product_quantities']
            
            ws.merge_cells(start_row=3, start_column=start_col + 2, end_row=3, end_column=start_col + 3)
            ws.cell(row=3, column=start_col + 2).value = temp_data['actual_data']['product_quantities'] 
            
            ws.merge_cells(start_row=4, start_column=start_col, end_row=4, end_column=start_col + 1)
            ws.cell(row=4, column=start_col).value = f"$ {temp_data['planned_data']['product_money']}"
            
            ws.merge_cells(start_row=4, start_column=start_col + 2, end_row=4, end_column=start_col + 3)
            ws.cell(row=4, column=start_col + 2).value = f"$ {temp_data['actual_data']['product_money']}" 
            
            ws.cell(row=5, column=start_col).value = "LƯỢNG LÃNH"
            ws.cell(row=5, column=start_col + 1).value = "THÀNH TIỀN"
            ws.cell(row=5, column=start_col + 2).value = "LƯỢNG LÃNH"
            ws.cell(row=5, column=start_col + 3).value = "THÀNH TIỀN"
        
        # Căn giữa và định dạng border cho tất cả các ô đã merge
        for i in range(len(data['datetime_data'])):
            start_col = 5 + 4 * i
            for row in ws.iter_rows(min_row=1, max_row=5, min_col=start_col, max_col=start_col + 3):
                for cell in row:
                    cell.alignment = align_center
                    cell.border = thin_border
                    cell.font = bold_font

        # Đặt chiều rộng cột đủ để hiển thị tiêu đề đầy đủ
        column_widths = {
            'A': 15, 'B': 15, 'C': 10, 'D': 10, 'E': 15, 'F': 15, 'G': 15, 'H': 15
        }
        
        for i in range(len(data['datetime_data'])):
            start_col = 5 + 4 * i
            column_widths[openpyxl.utils.get_column_letter(start_col)] = 15
            column_widths[openpyxl.utils.get_column_letter(start_col + 1)] = 15
            column_widths[openpyxl.utils.get_column_letter(start_col + 2)] = 15
            column_widths[openpyxl.utils.get_column_letter(start_col + 3)] = 15

        for col, width in column_widths.items():
            ws.column_dimensions[col].width = width

        # Lưu workbook vào BytesIO
        output = io.BytesIO()
        wb.save(output)
        output.seek(0)

        return Response(
            output,
            mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": "attachment;filename=cnc_receipt.xlsx"}
        )
    except Exception as e:
        ret = {
            'status': False,
            'message': str(e)
        }
        return jsonify(ret), 500