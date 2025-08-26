from constants.http_status_code import *
from flask import Blueprint, request, jsonify
from werkzeug.security import check_password_hash, generate_password_hash
from flask_jwt_extended import jwt_required, create_access_token, create_refresh_token, get_jwt_identity
from flasgger import swag_from
from database import *
from error_handle import *
import requests
import traceback
from json import dumps
import json
from collections import Counter
from utils.database import *
from controller.auth_middleware import *
from constants.permission_code import *
from dotenv import load_dotenv

# Tải các biến môi trường từ file .env
load_dotenv()

work_order = Blueprint("work_order", __name__, url_prefix="/api/v1/work_order")

@work_order.get("/machine_details/<string:work_order>")
@swag_from("../docs/work_order/machine_details.yaml")
@token_required_and_permissions
def machine_details(work_order):#role, permissions, work_order):
    try:
        # Create connection
        conn = get_db_connection()
        cursor = conn.cursor()

        # # Check xem có phải Manager không?
        # if role < 100:
        #     ret = {
        #         'status':False,
        #         'message':'Sorry, permission denied!'
        #     }
        #     return jsonify(ret), HTTP_403_FORBIDDEN
        
        # # Check xem có permission không?
        # id_permission = CNC_MANAGER_HISTORY_VIEW
        # binary_number = bin(int(permissions, 16))[2:]

        # cursor.execute("select count(*) from [KnifeCNCSystem].[dbo].[Permission_Name]")
        # num_permissions = cursor.fetchone()

        # binary_number = binary_number.zfill(num_permissions[0])
        # permission_value = binary_number[-id_permission]

        # if not int(permission_value):
        #     ret = {
        #         'status':False,
        #         'message':'Sorry, your role does not have this permission!'
        #     }
        #     return jsonify(ret), HTTP_403_FORBIDDEN
        
        # Lấy số lượng con hàng của công đơn được quét
        cursor.execute("select ReleasedQTY from [KnifeCNCSystem].[dbo].[Work_order] where Workorder = '"+ work_order +"'")
        release_quantity = cursor.fetchone()

        # Lấy thông tin chi tiết {'machine': x, 'count_setting': y} của tất cả các máy
        cursor.execute("if (select COUNT(*) from [KnifeCNCSystem].[dbo].[CNC_Setting_Count] where Work_Order = '"+ work_order +"') = 0 begin select b.MC_Name, b.Count_default, '{}' as Knife_Infor_Setting from (select top(1) * from [KnifeCNCSystem].[dbo].[Work_order] where Workorder = '"+work_order+"' order by ID desc) a, [KnifeCNCSystem].[dbo].[Machine] b where SUBSTRING(a.Productname, LEN(a.Productname) -  CHARINDEX('-',REVERSE(a.Productname)) + 2, LEN(a.Productname)) = b.DMC_Product end else begin select c.Machine, c.Count_setting, c.Knife_Infor_Setting from [KnifeCNCSystem].[dbo].[CNC_Setting_Count] c where c.Work_Order = '"+ work_order +"' and c.Time_Update = (select top(1) Time_Update from [KnifeCNCSystem].[dbo].[CNC_Setting_Count] where Work_Order = '" + work_order + "' order by Time_Update desc) end;")
        machine_infor = cursor.fetchall()

        # Nếu lấy dữ liệu ra trống ở 1 trong 2 fetch trên
        if is_query_result_empty(release_quantity):
            ret = {
                'status':False,
                'message':'Not exist this work order!'
            }
            return jsonify(ret), HTTP_400_BAD_REQUEST
        
        # Nếu có dữ liệu thì tiếp tục xử lý
        ret = {
                'status':True,
                'message':'Get machine details successfully!',
            }

        machine_infor_list = []

        for item in machine_infor:
            if item[2] == "{}":
                machine_infor_list.append({'machine-code': item[0].strip(), 'count-setting': item[1], 'knife-infor-setting': []})
            else:
                machine_infor_list.append({'machine-code': item[0].strip(), 'count-setting': item[1], 'knife-infor-setting': json.loads(item[2])})
        
        ret['data'] = {'release-quantity': release_quantity[0], 'machine-details': machine_infor_list}
        return jsonify(ret), HTTP_200_OK
    except Exception as e:
        ret = {
            'status':False,
            'message': str(e)
        }
        Systemp_log(traceback.format_exc(), "machine_details").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close() 

@work_order.get("/knife_machine_infors/<string:machine>/<int:count>")
@swag_from("../docs/work_order/knife_machine_infors.yaml")
def knife_machine_infors(machine, count):
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        # Lấy thông tin chi tiết {'machine': x, 'count_setting': y} của tất cả các máy
        cursor.execute("select Machine_name, ToolType, SUM(case when '"+ str(count)+"' % ToolUseage = 0 then FLOOR(cast('"+ str(count)+"' as decimal)/ToolUseage) else FLOOR(cast('"+ str(count)+"' as decimal)/ToolUseage) + 1 end) as Num_Of_Knifes from [KnifeCNCSystem].[dbo].[Bom] where Machine_name = '"+ machine +"' group by Machine_name, ToolType")
        knife_machine_infor = cursor.fetchall()

        # If data from query is empty
        if is_query_result_empty(knife_machine_infor):
            ret = {
                'status':False,
                'message':'Not exist knife in this machine!'
            }
            return jsonify(ret), HTTP_400_BAD_REQUEST
        
        # Elif data from query is not empty
        ret = {
                'status':True,
                'message':'Get knife detail of machine successfully!',
            }

        knife_infor_list = []

        for item in knife_machine_infor:
            knife_infor_list.append({'tool_type': item[1].strip(), 'num_of_knifes': int(item[2])})
        
        ret['data']  = knife_infor_list
        return jsonify(ret), HTTP_200_OK
    except Exception as e:
        ret = {
            'status':False,
            'message': str(e)
        }
        Systemp_log(str(e), "knife_machine_infors").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()
 
# Extra functions
def get_machine_details(work_order):
    base_url = os.getenv('BASE_URL')
    url = f'{base_url}/work_order/machine_details/{work_order}'

    print(url)

    try:
        Req = requests.get(url)
        Req.raise_for_status()  # Kiểm tra lỗi HTTP status code
        return Req.json()
    except requests.exceptions.RequestException as e:
        print(f"An error occurred: {e}")

def get_knife_machine_infors(machine, count):
    base_url = os.getenv('BASE_URL')
    url = f'{base_url}/work_order/knife_machine_infors/{machine}/{count}'

    try:
        Req = requests.get(url)
        Req.raise_for_status()  # Kiểm tra lỗi HTTP status code
        return Req.json()
    except requests.exceptions.RequestException as e:
        print(f"An error occurred: {e}")

# API lưu dữ liệu machine + knife_details
@work_order.post('/save_count_setting/<string:work_order>')
@swag_from('../docs/work_order/save_machine_count_setting.yaml')
@token_required_and_permissions
def save_machine_count_setting(role, permissions, work_order):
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
        id_permission = CNC_MANAGER_SETTINGS_VIEW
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

        # Cấu trúc dữ liệu đầu vào dạng: {'data': [{'machine': xxxxxx, 'count_setting': yyyyyy}]}
        machine_count_setting_data = request.json['data']
        
        # Thời gian lưu machine setting count
        time_save = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        # Lưu setting count cho từng machine
        for machine in machine_count_setting_data:
            # lấy dữ liệu dao cụ thể cho từng machine
            print(machine)
            knife_details_dict = get_knife_machine_infors(machine['machine-code'], machine['count-setting'])
            if knife_details_dict  == None:
                knife_details_dict = {"data": []}

            print("insert into [KnifeCNCSystem].[dbo].[CNC_Setting_Count](Work_Order, Machine, Time_Update, Count_setting, Knife_Infor_Setting)"
                " values ('"+ work_order +"', '" + machine['machine_code'] + "', '" + time_save + "', '"+ machine['count_setting'] +"', '"+ dumps(knife_details_dict["data"]) +"')")
            cursor.execute("insert into [KnifeCNCSystem].[dbo].[CNC_Setting_Count](Work_Order, Machine, Time_Update, Count_setting, Knife_Infor_Setting)"
                " values ('"+ work_order +"', '" + machine['machine_code'] + "', '" + time_save + "', '"+ machine['count_setting'] +"', '"+ dumps(knife_details_dict["data"]) +"')")
            conn.commit()

        # Nếu lưu thành công thì trả về response sau
        ret = {
            'status':True,
            'message':'Save data successfully!',
            'data': get_machine_details(work_order)['data']
        }
        return jsonify(ret), HTTP_201_CREATED
    except Exception as e:
        ret = {
            'status':False,
            'message':'Save Data Fail'
        }
        Systemp_log(traceback.format_exc(), "save_machine_count_setting").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close() 

# API lấy thông tin chi tiết của các dao từ các machine
@work_order.get("/knife_machine_workorder_details/<string:work_order>")
@swag_from("../docs/work_order/knife_machine_workorder_details.yaml")
def knife_machine_workorder_details(work_order):
    try:
        work_order_dict = get_machine_details(work_order)

        # Nếu lấy dữ liệu ra trống ở 1 trong 2 fetch trên
        if is_query_result_empty(work_order_dict):
            ret = {
                'status':False,
                'message':'Not exist this work order!'
            }
            return jsonify(ret), HTTP_400_BAD_REQUEST
        
        work_order_dict = work_order_dict['data']['machine-details']
        
        # Nếu có dữ liệu thì tiếp tục xử lý
        ret = {
                'status':True,
                'message':'Get machine, knife detail for work order successfully!',
            }
        
        # Biến check xem đã lưu dữ liệu count_setting cho công đơn này chưa
        check_save_machine_countsetting = False
        
        for machine_detail in work_order_dict:
            if machine_detail['count-setting'] != 0:
                check_save_machine_countsetting = True
                break

        if not check_save_machine_countsetting:
            for machine_detail in work_order_dict:
                machine_detail['knife-infor-setting'] = []

            ret['data'] = work_order_dict
            return jsonify(ret), HTTP_200_OK

        # Lượt qua lần lượt rồi add dữ liệu knife_machine_infor của từng machine vào
        for machine_infor in work_order_dict:
            machine_infor['knife-details'] = machine_infor.pop('knife-infor-setting')

        # Thêm dữ liệu vô ret
        ret['data'] = work_order_dict
        return jsonify(ret), HTTP_200_OK

    except Exception as e:
        ret = {
            'status':False,
            'message': str(e)
        }
        Systemp_log(traceback.format_exc(), "knife_machine_workorder_details").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR

# API lấy thông tin chi tiết của các dao từ các machine
@work_order.get("/knife_workorder_details/<string:work_order>")
@swag_from("../docs/work_order/knife_workorder_details.yaml")
def knife_workorder_details(work_order):#role, permissions, work_order):
    try:
        # Create connection
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # # Check xem có phải Manager không?
        # if role < 100:
        #     ret = {
        #         'status':False,
        #         'message':'Sorry, permission denied!'
        #     }
        #     return jsonify(ret), HTTP_403_FORBIDDEN
        
        # # Check xem có permission không?
        # id_permission = CNC_MANAGER_HISTORY_VIEW_MACHINE_DETAILS
        # binary_number = bin(int(permissions, 16))[2:]

        # cursor.execute("select count(*) from [KnifeCNCSystem].[dbo].[Permission_Name]")
        # num_permissions = cursor.fetchone()

        # binary_number = binary_number.zfill(num_permissions[0])
        # permission_value = binary_number[-id_permission]

        # if not int(permission_value):
        #     ret = {
        #         'status':False,
        #         'message':'Sorry, your role does not have this permission!'
        #     }
        #     return jsonify(ret), HTTP_403_FORBIDDEN
        
        work_order_dict = get_machine_details(work_order)

        # Nếu lấy dữ liệu ra trống ở 1 trong 2 fetch trên
        if is_query_result_empty(work_order_dict):
            ret = {
                'status':False,
                'message':'Not exist this work order!'
            }
            return jsonify(ret), HTTP_400_BAD_REQUEST
        
        # Nếu dữ liệu không trống thì lấy dữ liệu sâu hơn
        work_order_dict = work_order_dict['data']['machine-details']

        # Nếu có dữ liệu thì tiếp tục xử lý
        ret = {
                'status':True,
                'message':'Get knife details of work order successfully!',
            }
        
        # biến check xem đã lưu dữ liệu count_setting cho công đơn này chưa
        num_machine_save_count_setting = 0
        for machine_detail in work_order_dict:
            if machine_detail['count-setting'] != 0:
                num_machine_save_count_setting += 1

        if num_machine_save_count_setting == 0:
            ret = {
                'status':False,
                'message':'Count setting has not been saved yet!'
            }
            return jsonify(ret), HTTP_400_BAD_REQUEST

        # Lượt qua lần lượt rồi add dữ liệu knife_machine_infor của từng machine vào
        for machine_infor in work_order_dict:
            machine_infor['knife-details'] = machine_infor.pop('knife-infor-setting')

        # Lấy ra những con dao trùng rồi sau đó ghép lại
        sum_dict = Counter({})
        for machine_infor in work_order_dict:
            temp_dict = {}
            for knife_info in machine_infor['knife-details']:
                temp_dict[knife_info['tool-type']] = knife_info['num-of-knifes']

            sum_dict = sum_dict + Counter(temp_dict)

        ret['data'] = []

        # Thêm dữ liệu vô ret
        for item in sum_dict.items():
            ret['data'].append({'tool-type': item[0], 'num-of-knifes': item[1]})

        return jsonify(ret), HTTP_200_OK
    except Exception as e:
        ret = {
            'status':False,
            'message': str(e)
        }
        Systemp_log(traceback.format_exc(), "knife_workorder_details").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    
# api cuối
'''
input: dmc_product (example: A1811036), total (số lượng con hàng cần sản xuất của công đơn)
output: từ dmc_product -> tra trong bảng Bom ra toàn bộ các máy, sau đó chia đều số lượng con hàng dựa trên số lượng máy 
'''
# đúng
@work_order.get("/get_numofknikes_by_dmcproduct/<string:dmc>/<int:count>")
@swag_from("../docs/work_order/get_numofknikes_by_dmcproduct.yaml")
def get_numofknikes_by_dmcproduct(dmc, count):
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        # Lấy số lượng con hàng của công đơn được quét
        cursor.execute("select distinct Machine_name from [KnifeCNCSystem].[dbo].[Bom] where DMC_Product = '" + dmc + "'")
        machine_list = cursor.fetchall()
        conn.close()

        # Nếu lấy dữ liệu ra trống ở 1 trong 2 fetch trên
        if is_query_result_empty(machine_list):
            ret = {
                'status':False,
                'message':'There is no machine that produces this product code'
            }
            return jsonify(ret), HTTP_400_BAD_REQUEST
        
        # Nếu có dữ liệu thì tiếp tục xử lý
        ret = {
                'status':True,
                'message':'Get amount knives by dmc successfully!',
            }

        if int(count % len(machine_list)) == 0:
            machine_count_setting = [int(count / len(machine_list))] * len(machine_list)
        else:
            machine_count_setting = [int(count / len(machine_list))] * len(machine_list)
            machine_count_setting.append(count % len(machine_list))

        print(machine_count_setting)

        sum_dict = Counter({})
        for idx, item in enumerate(machine_list):
            knife_details_dict = get_knife_machine_infors(item[0], machine_count_setting[idx])
            if knife_details_dict != 'null':
                knife_details_list = knife_details_dict['data']
            else:
                knife_details_list = []

            temp_dict = {}
            for knife_detail in knife_details_list:
                temp_dict[knife_detail['tool-type']] = knife_detail['num-of-knifes']

            sum_dict = sum_dict + Counter(temp_dict)

        ret['data'] = sum_dict
        return jsonify(ret), HTTP_200_OK
    except Exception as e:
        ret = {
            'status':False,
            'message': str(e)
        }
        Systemp_log(traceback.format_exc(), "machine_details").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close() 
    
# lấy ra top 10 thông tin chi tiết mã công đơn gần nhất đã đăng ký 
@work_order.get("/top_n_knife_machine_workorder_details/<string:work_order>/<int:top_n>")
@swag_from("../docs/work_order/top_n_knife_machine_workorder_details.yaml")
def top_n_knife_machine_workorder_details(work_order, top_n):
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        # Lấy số lượng con hàng của công đơn được quét
        cursor.execute("select * from [KnifeCNCSystem].[dbo].[CNC_Setting_Count] where Work_Order = '" + work_order + "'")
        release_quantity = cursor.fetchall()

        # Nếu lấy dữ liệu ra trống ở 1 trong 2 fetch trên
        if is_query_result_empty(release_quantity):
            ret = {
                'status':False,
                'message':'Not exist this work order!'
            }
            return jsonify(ret), HTTP_400_BAD_REQUEST
        
        # Nếu có dữ liệu thì tiếp tục xử lý
        ret = {
                'status':True,
                'message':'Get details machine, knife of top n work order successfully!',
            }

        sum_dict = {}
        for item in release_quantity:
            # (44, '531NC-240100023', 'MC16', datetime.datetime(2024, 1, 31, 10, 40, 6), 900, '[{"num_of_knifes": 3, "tool_type": "FGBA01-D8.8X75XSD10"}, {"num_of_knifes": 3, "tool_type": "FGBA03-3.8X23X4DX74L"}, {"num_of_knifes": 5, "tool_type": "FGBA05-4X60"}, {"num_of_knifes": 1, "tool_type": "FGBD01-4EN-4X90X110"}, {"num_of_knifes": 3, "tool_type": "FGBD01-4EN-D090-L075"}, {"num_of_knifes": 3, "tool_type": "FGBD01-4EN-D52050L"}, {"num_of_knifes": 23, "tool_type": "FGBDA2-WNMX060308"}, {"num_of_knifes": 9, "tool_type": "FGBE07-9.03X36X125L"}]')
            print(item)

            if str(item[3]) in sum_dict:
                sum_dict[str(item[3])].append({'work-order': item[1], 'machine-code': item[2], 'count-setting': item[4], 'knife-details': json.loads(item[5])})
            else:
                sum_dict[str(item[3])] = [{'work-order': item[1], 'machine-code': item[2], 'count-setting': item[4], 'knife-details': json.loads(item[5])}]
            

        list_desc = []
        for item in sum_dict.items():
            list_desc.append(item)

        list_desc.sort(key=lambda item:item[0], reverse=True)

        final_dict = {}
        for item in list_desc[:top_n]:
            final_dict[item[0]] = item[1]
        
        standard_dict = []
        # Chuyển đổi cấu trúc thành dạng chuẩn
        for item in final_dict.items():
            work_order_dict = {}
            work_order_dict['time-update'] = item[0]
            work_order_dict['work-order'] = item[1][0]['work-order']
            work_order_dict['machine-details'] = []

            for machine_infor in item[1]:
                machine_dict = {}
                machine_dict['machine-code'] = machine_infor['machine-code']
                machine_dict['count-setting'] = machine_infor['count-setting']
                machine_dict['knife-infor-setting'] = machine_infor['knife-details']
                
                work_order_dict['machine-details'].append(machine_dict)

            # Thêm mới
            standard_dict.append(work_order_dict)

        ret['data']  = standard_dict
        return jsonify(ret), HTTP_200_OK
    except Exception as e:
        ret = {
            'status':False,
            'message': str(e)
        }
        Systemp_log(traceback.format_exc(), "top_n_knife_machine_workorder_details").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()
    
@work_order.get("/search_by_time/<string:time_start>/<string:time_end>")
@swag_from("../docs/work_order/search_by_time.yaml")
@token_required_and_permissions
def search_by_time(role, permissions, time_start, time_end):
    try:
        # Create connect 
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
        id_permission = CNC_MANAGER_HISTORY_VIEW_MACHINE_DETAILS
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
 
        # Lấy số lượng con hàng của công đơn được quét
        print("select * from [KnifeCNCSystem].[dbo].[CNC_Setting_Count] where Time_Update >= '"+ time_start +"' and Time_Update <= '"+ time_end +"'")
        cursor.execute("select * from [KnifeCNCSystem].[dbo].[CNC_Setting_Count] where Time_Update >= '"+ time_start +"' and Time_Update <= '"+ time_end +"'")
        release_quantity = cursor.fetchall()

        # Nếu có dữ liệu thì tiếp tục xử lý
        ret = {
                'status':True,
                'message':'Get list cnc count settings successfully!',
            }

        if release_quantity is None:
            ret = {
                    'status':False,
                    'message':'Not exist data!'
                }
            return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
        
        if len(release_quantity) == 0:
            ret['data'] = []
            return jsonify(ret), HTTP_200_OK
        
        sum_dict = {}
        for item in release_quantity:
            if str(item[3]) in sum_dict:
                sum_dict[str(item[3])].append({'work-order': item[1], 'machine-code': item[2], 'count-setting': item[4], 'knife-details': json.loads(item[5])})
            else:
                sum_dict[str(item[3])] = [{'work-order': item[1], 'machine-code': item[2], 'count-setting': item[4], 'knife-details': json.loads(item[5])}]
            
        list_desc = []
        for item in sum_dict.items():
            list_desc.append(item)

        list_desc.sort(key=lambda item:item[0], reverse=True)

        final_dict = {}
        for item in list_desc:
            final_dict[item[0]] = item[1]

        standard_dict = []
        # Chuyển đổi cấu trúc thành dạng chuẩn
        for item in final_dict.items():
            work_order_dict = {}
            work_order_dict['time-update'] = item[0]
            work_order_dict['work-order'] = item[1][0]['work-order']

            # Get count setting with work_order_code
            print("select ReleasedQTY from [KnifeCNCSystem].[dbo].[Work_order] where Workorder = '" + item[1][0]['work-order'] + "'")
            cursor.execute("select ReleasedQTY from [KnifeCNCSystem].[dbo].[Work_order] where Workorder = '" + item[1][0]['work-order'] + "'")
            release_quantity = cursor.fetchone()
            
            count_setting = None
            if release_quantity is None or len(release_quantity) == 0:
                count_setting = 0
            else:
                count_setting = release_quantity[0]
            work_order_dict['count-setting'] = count_setting

            work_order_dict['machine-details'] = []

            for machine_infor in item[1]:
                machine_dict = {}
                machine_dict['machine-code'] = machine_infor['machine-code']
                machine_dict['count-setting'] = machine_infor['count-setting']
                machine_dict['knife-infor-setting'] = machine_infor['knife-details']
                
                work_order_dict['machine-details'].append(machine_dict)

            # Thêm mới
            standard_dict.append(work_order_dict)

        ret['data'] = standard_dict
        return jsonify(ret), HTTP_200_OK
    except Exception as e:
        ret = {
            'status':False,
            'message': str(e)
        }
        Systemp_log(traceback.format_exc(), "search_by_time").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close() 

def get_item_from_list_dicts(list_dicts, key):
    for item in list_dicts:
        if item['tool_type'] == key:
            return item
        
def remove_tool_type(list_dicts, tool_type_to_remove):
    # Sử dụng list comprehension để lọc các phần tử không có tool_type_to_remove
    updated_list = [item for item in list_dicts if item['tool_type'] != tool_type_to_remove]
    return updated_list
        
# api lưu dữ liệu machine + knife_details
@work_order.post('/save_knife_addition')
@swag_from('../docs/work_order/save_knife_addition.yaml')
@token_required_and_permissions
def save_knife_addition(role, permissions):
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
        id_permission = CNC_MANAGER_KNIFE_ADDITION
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

        # Lấy dữ liệu từ client
        work_order = request.json['work-order']
        username = request.json['username']
        machine_name = request.json['machine-name']
        count_setting = request.json['count-setting']
        knife_addition_details = request.json['knife-addition-details'] # từ request

        final_list_dicts_to_save = []

        # Kiểm tra xem trong các tool_type thuộc machine_name anh hiển gửi về thì cái nào có extra & extra != '0' & note rồi -> cộng dồn thêm số extra mới, công dồn thêm note
        print("select Knife_Infor_Setting from [KnifeCNCSystem].[dbo].[CNC_Setting_Count] where Work_Order = '"+ work_order +"' and Machine = '"+ machine_name +"' and Time_Update = (select top(1) Time_Update from [KnifeCNCSystem].[dbo].[CNC_Setting_Count] where Work_Order = '"+ work_order +"' order by Time_Update desc)")
        cursor.execute("select Knife_Infor_Setting from [KnifeCNCSystem].[dbo].[CNC_Setting_Count] where Work_Order = '"+ work_order +"' and Machine = '"+ machine_name +"' and Time_Update = (select top(1) Time_Update from [KnifeCNCSystem].[dbo].[CNC_Setting_Count] where Work_Order = '"+ work_order +"' order by Time_Update desc)")
        knife_infor_client = cursor.fetchone() # từ db

        now = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        # Sau khi lấy xong knife_infor_client -> nếu không thì 2 dòng code này sẽ bị None, vì Time_Update đã bị cập nhật
        # Từ dữ liệu knife_addition_details -> insert dữ liệu của work_order trong bảng CNC_Setting_Count với thời gian gần nhất vào bảng CNC_Setting_Count luôn với
        # Machine khác machine_name, sau đó insert dữ liệu mới
        cursor.execute("insert into [KnifeCNCSystem].[dbo].[CNC_Setting_Count] select y.Work_Order, y.Machine, '"+ now +"', y.Count_setting, y.Knife_Infor_Setting from [KnifeCNCSystem].[dbo].[CNC_Setting_Count] y where y.Time_Update = (select top(1) Time_Update from [KnifeCNCSystem].[dbo].[CNC_Setting_Count] where Work_Order = '"+ work_order +"' order by Time_Update desc) and y.Machine != '"+ machine_name +"' and y.Work_Order = '"+ work_order +"'")
        cursor.commit()

        # Kiểm tra xem kết quả truy vấn có tồn tại hay không
        print("knife_infor_client", knife_infor_client)
        
        if knife_infor_client:
            knife_infor_json = knife_infor_client[0]  # Lấy giá trị từ kết quả truy vấn

            # Chuyển đổi chuỗi JSON sang list Python
            knife_infor_list = json.loads(knife_infor_json) # final từ db

            final_list_dicts_to_save = knife_infor_list

            # Duyệt qua các phần tử của knife_addition_details để xem tool_type nào thêm mới
            for item in knife_addition_details:
                if 'extra' in item:
                    print(item)
                    if item['extra'] != '0':
                        final_extra = None
                        final_note = None

                        item_dict_from_db = get_item_from_list_dicts(knife_infor_list, item['tool_type'])
                        print(item_dict_from_db)

                        if 'extra' not in item_dict_from_db or ('extra' in item_dict_from_db and item_dict_from_db['extra'] == '0'):
                            final_extra = item['extra']
                            final_note = item['note']
                        else:
                            final_extra = item_dict_from_db['extra'] + ' + ' + item['extra']
                            final_note = item_dict_from_db['note'] + '\n' + item['note']

                        item_need_add = {'tool_type': item['tool_type'], 'num_of_knifes': item['num_of_knifes'], 'extra': final_extra, 'note': final_note}

                        print("final_extra: ", final_extra)
                        print("final_note: ", final_note)

                        # Lưu dữ liệu vô bảng lịch sử bổ sung dao
                        cursor.execute("insert into [KnifeCNCSystem].[dbo].[Knife_Additions_History] values ('"+ work_order +"', '"+ machine_name +"', '"+ item['extra'] +"', '"+ now +"', '"+ item['note'] +"', '"+ username +"')")
                        cursor.commit()

                        final_list_dicts_to_save = remove_tool_type(final_list_dicts_to_save, item['tool_type'])
                        final_list_dicts_to_save.append(item_need_add)


            # Lưu dữ liệu thông tin bổ sung dao của machine_name vào database ngay sau đó
            print((work_order, machine_name, now, count_setting, dumps(final_list_dicts_to_save)))
            cursor.execute("""
                INSERT INTO [KnifeCNCSystem].[dbo].[CNC_Setting_Count] 
                VALUES (?, ?, ?, ?, ?)
                """, 
                work_order, machine_name, now, count_setting, dumps(final_list_dicts_to_save))
            cursor.commit()
            
        # Nếu có dữ liệu thì tiếp tục xử lý
        ret = {
                'status':True,
                'message':'Save knife additions successfully!',
                'data': get_machine_details(work_order)['data']
            }
        
        return jsonify(ret), HTTP_200_OK
    except Exception as e:
        ret = {
            'status':False,
            'message':'Save data fail!',
            'error': str(e)
        }
        Systemp_log(traceback.format_exc(), "save_knife_addition").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close() 
    
# Lấy danh sách tất cả product
@work_order.get('/machine_names/<string:work_order>') 
@swag_from('../docs/work_order/get_standard_machine_names.yaml')
def get_standard_machine_names(work_order):
    try:
        # Tạo cusor để kết nối với database
        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute("select b.MC_Name from (select top(1) * from [KnifeCNCSystem].[dbo].[Work_order] where Workorder = '"+ work_order +"' order by ID desc) a, [KnifeCNCSystem].[dbo].[Machine] b where SUBSTRING(a.Productname, LEN(a.Productname) -  CHARINDEX('-',REVERSE(a.Productname)) + 2, LEN(a.Productname)) = b.DMC_Product")
        machine_name_list = cursor.fetchall()

        # Nếu lấy dữ liệu ra trống
        if machine_name_list == None:
            ret = {
                'status':False,
                'message':'This work order does not have any machine!'
            }
            return jsonify(ret), HTTP_400_BAD_REQUEST

        # Nếu all_records được truy vấn thành công
        ret = {
                'status':True,
                'message':'Success',
                'data': []
            }
        
        if len(machine_name_list) == 0:
            ret['data'] = None                  
            return jsonify(ret), HTTP_200_OK

        for item in machine_name_list:
            ret["data"].append(item[0])
        
        return jsonify(ret), HTTP_200_OK
    except Exception as e:
        ret = {
            'status':False,
            'message': str(e)
        }
        Systemp_log(traceback.format_exc(), "machine_name_list").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()
    
@work_order.post('/search')
@swag_from('../docs/work_order/search_data.yaml')
@token_required_and_permissions
def get_search_data(role, permissions):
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
        id_permission = CNC_MANAGER_SETTINGS_VIEW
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
        
        # Lấy dữ liệu coat_name
        work_shop = request.json['work-shop']

        # Lấy dữ liệu datetime_start, datetime_end, location
        datetime_start = request.json['time-start']
        datetime_end = request.json['time-end']  

        cursor.execute("select * from [KnifeCNCSystem].[dbo].[Work_order] where Time_Start >= '"+ datetime_start +"' and Time_Close <= '"+ datetime_end +"' and Workorder like '%"+ work_shop +"'")
        all_records = cursor.fetchall()

        # Nếu lấy dữ liệu ra trống
        if all_records == None:
            ret = {
                'status':False,
                'message':'Not exist data!'
            }
            return jsonify(ret), HTTP_400_BAD_REQUEST

        # Nếu có máy
        ret = {
                'status':True,
                'message':'Success',
                'data':{}
            }
        
        if len(all_records) == 0:
            ret['data'] = None
            return jsonify(ret), HTTP_200_OK
        
        for item in all_records:
            id, work_order_temp, product_name, release_datetime, released_quantity, datetime_start_temp, datetime_end_temp, status = item
            ret['data'].append({
                'work-order': work_order_temp,
                'product-name': product_name,
                'release-datetime': release_datetime,
                'release-quantity': released_quantity,
                'time-start': datetime_start_temp.strftime('%Y-%m-%d %H:%M:%S') if datetime_start_temp is not None else datetime_start_temp,
                'time-end': datetime_end_temp.strftime('%Y-%m-%d %H:%M:%S') if datetime_end_temp is not None else datetime_end_temp,
                'status': status
            })

        return jsonify(ret), HTTP_200_OK
    except Exception as e:
        ret = {
            'status':False,
            'message': str(e)
        }
        Systemp_log(traceback.format_exc(), "dmc_data").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()