from constants.http_status_code import *
from flask import Blueprint, request, jsonify
from werkzeug.security import check_password_hash, generate_password_hash
from flask_jwt_extended import jwt_required, create_access_token, create_refresh_token, get_jwt_identity
from flasgger import swag_from
from database import *
from error_handle import *
from utils.database import *
import traceback
from controller.auth_middleware import *
from constants.permission_code import *

vending = Blueprint("vending", __name__, url_prefix="/api/v1/vending")
    
# CREATE 
@vending.post('')
@swag_from('../docs/vending/add_new_vending_machine_record.yaml')
@token_required_and_permissions
def add_new_vending_machine_record(role, permissions):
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
        id_permission = CUTTER_MANAGER_ADD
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

        area = request.json['area']
        position = request.json['position']
        cutter_model = request.json['cutter-model']
        cutter_type = request.json['cutter-type']
        knife_number = request.json['knife-number']
        available = request.json['available']
        remarks = request.json['remarks']

        # Get real time add vending and row, col
        time_add = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        row = str(int(position[1:2]) - 1)
        col = position[2:3]

        # Check if vending already exist
        cursor.execute("select * from [KnifeCNCSystem].[dbo].[Vending] where Area = '" + area + "' and Position = '" + position + "'")
        count_record_dups = cursor.fetchall()
        
        if len(count_record_dups) > 0:
            ret = {
                    'status':False,
                    'message':'This data already exists!'
                }
            return jsonify(ret), HTTP_400_BAD_REQUEST
        
        print("insert into [KnifeCNCSystem].[dbo].[Vending](Area, Position, Row, Col, CutterModel, CutterType, KnifeNumber, Available, LastReplenishTime, Remarks)"
            " values ('" + area + "', '" + position + "', '" + row + "', '" + col + "', '" + cutter_model + "', '" + cutter_type + "', '" + knife_number + "', '" + available + "', '" + time_add+ "', '" + remarks + "')")
        cursor.execute("insert into [KnifeCNCSystem].[dbo].[Vending](Area, Position, Row, Col, CutterModel, CutterType, KnifeNumber, Available, LastReplenishTime, Remarks)"
            " values ('" + area + "', '" + position + "', '" + row + "', '" + col + "', '" + cutter_model + "', '" + cutter_type + "', '" + knife_number + "', '" + available + "', '" + time_add+ "', '" + remarks + "')")
        conn.commit()

        # If insert data to vending table successfully
        ret = {
            'status':True,
            'message':'Save data successfully!'
        }

        return jsonify(ret), HTTP_201_CREATED
    except Exception as e:
        ret = {
            'status':False,
            'message':'Save data failed!'
        }
        Systemp_log(str(e), "add_new_vending_machine_record").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close() 
    
# UPDATE
@vending.put('/<string:area>/<string:position>')
@swag_from('../docs/vending/update_one_vending_machine_record.yaml')
@token_required_and_permissions
def update_one_vending_machine_record(role, permissions, area, position):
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
        id_permission = CUTTER_MANAGER_UPDATE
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
        
        # Processing inputs
        row = request.json['row']
        col = request.json['col']
        cutter_model = request.json['cutter-model']
        cutter_type = request.json['cutter-type']
        knife_number = request.json['knife-number']
        available = request.json['available']
        last_replenish_time = request.json['last-replenish-time']
        remarks = request.json['remarks']

        # Check if this vending machine is not exist
        cursor.execute("select * from [KnifeCNCSystem].[dbo].[Vending] where Area = '" + area + "' and Position = '" + position + "'")
        count_record_dups = cursor.fetchall()

        if is_query_result_empty(count_record_dups):
            ret = {
                    'status':False,
                    'message':'This data does not exist!'
                }
            return jsonify(ret), HTTP_400_BAD_REQUEST
        
        print("update [KnifeCNCSystem].[dbo].[Vending] set Row = '" + row + "', Col = '" + col + "', CutterModel = '" + cutter_model + "', KnifeNumber = '" + knife_number + "', CutterType = '" + cutter_type + "', Available = '" + available + "', LastReplenishTime = '" + last_replenish_time + "', Remarks = '" + remarks + "' where Area = '" + area + "' and Position = '" + position + "'")
        cursor.execute("update [KnifeCNCSystem].[dbo].[Vending] set Row = '" + row + "', Col = '" + col + "', CutterModel = '" + cutter_model + "', KnifeNumber = '" + knife_number + "', CutterType = '" + cutter_type + "', Available = '" + available + "', LastReplenishTime = '" + last_replenish_time + "', Remarks = '" + remarks + "' where Area = '" + area + "' and Position = '" + position + "'")
        conn.commit()

        # If update data from Vending table successfully
        ret = {
            'status':True,
            'message':'Update Data Successfully'
        }
        
        return jsonify(ret), HTTP_200_OK
    except Exception as e:
        ret = {
            'status':False,
            'message': str(e)
        }
        Systemp_log(str(e), "update_one_vending_machine_record").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close() 
    
# READ
@vending.get("")
@swag_from("../docs/vending/get_all_vending_machine_datas.yaml")
@token_required_and_permissions
def get_all_vending_machine_datas(role, permissions):
    try:
        # Create connection
        conn = get_db_connection()
        cursor = conn.cursor()

        # Check xem có phải Manager không?
        if role < 1:
            ret = {
                'status':False,
                'message':'Sorry, permission denied!'
            }
            return jsonify(ret), HTTP_403_FORBIDDEN
        
        # Check xem có permission không?
        id_permission = CUTTER_MANAGER_VIEW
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
        
        cursor.execute("select * FROM [KnifeCNCSystem].[dbo].[Vending]")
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
                'message':'Get all vending machines successfully!',
                'data':[]
            }
        
        for item in all_records:
            idx, area, position, row, col, cutter_model, knife_number, cutter_type, available, last_replenish_time, remarks = item
            if last_replenish_time is not None:
                last_replenish_time_formatted = last_replenish_time.strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
            ret['data'].append({
                'area':area.strip(),
                'position':position.strip(),
                'row':row,
                'col':col,
                'cutter-model':cutter_model.strip(),
                'knife-number':knife_number,
                'cutter-type':cutter_type.strip(),
                'available':available,
                'last-replenish-time':last_replenish_time_formatted,
                'remarks':remarks.strip()
            })

        ret['data'].sort(key=lambda item:item['position'], reverse=False)

        return jsonify(ret), HTTP_200_OK
    except Exception as e:
        ret = {
            'status':False,
            'message': str(e)
        }
        Systemp_log(traceback.format_exc(), "get_all_vending_machine_datas").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

# DELETE
@vending.delete('/<string:area>/<string:position>')
@swag_from('../docs/vending/delete_one_vending_machine_record.yaml')
@token_required_and_permissions
def delete_one_vending_machine_record(role, permissions, area, position):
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
        id_permission = CUTTER_MANAGER_DELETE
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

        # Check if this vending machine is not exist
        cursor.execute("select * from [KnifeCNCSystem].[dbo].[Vending] where Area = '" + area + "' and Position = '" + position + "'")
        count_record_dups = cursor.fetchall()

        if is_query_result_empty(count_record_dups):
            ret = {
                    'status':False,
                    'message':'This data does not exist'
                }
            return jsonify(ret), HTTP_400_BAD_REQUEST
        
        print("delete from [KnifeCNCSystem].[dbo].[Vending] where Area = '" + area + "' and Position = '" + position + "'")
        cursor.execute("delete from [KnifeCNCSystem].[dbo].[Vending] where Area = '" + area + "' and Position = '" + position + "'")
        conn.commit()

        # If delete data to Vending table successfully
        ret = {
            'status':True,
            'message':'Delete data successfully!'
        }

        return jsonify(ret), HTTP_200_OK
    except Exception as e:
        ret = {
            'status':False,
            'message': str(e)
        }
        Systemp_log(str(e), "delete_one_vending_machine_record").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close() 

# HISTORY
@vending.get("/histories")
@swag_from("../docs/vending/get_all_vending_history_datas.yaml")
@token_required_and_permissions
def get_all_vending_history_datas(role, permissions):
    try:
        # Create connection
        conn = get_db_connection()
        cursor = conn.cursor()

        # Check xem có phải Manager không?
        if role < 1:
            ret = {
                'status':False,
                'message':'Sorry, permission denied!'
            }
            return jsonify(ret), HTTP_403_FORBIDDEN
        
        # Check xem có permission không?
        id_permission = VENDING_MACHINE_HISTORY_VIEW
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
        
        cursor.execute("select * FROM [KnifeCNCSystem].[dbo].[Vending_Historry]")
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
                'message':'Get all vending histories succesfully!',
                'data':[]
            }
        
        for item in all_records:
            idx, machine_name, msnv, position, cutter_model, time_get = item
            ret['data'].append({
                'machine-name':machine_name,
                'msnv':msnv,
                'position':position.strip(),
                'cutter-model':cutter_model.strip(),
                'time-get':time_get,
            })

        return jsonify(ret), HTTP_200_OK
    except Exception as e:
        ret = {
            'status':False,
            'message': str(e)
        }
        Systemp_log(traceback.format_exc(), "get_all_vending_history_datas").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close() 