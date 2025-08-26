from constants.http_status_code import *
from flask import Blueprint, app, request, jsonify
from werkzeug.security import check_password_hash, generate_password_hash
from flask_jwt_extended import jwt_required, create_access_token, create_refresh_token, get_jwt_identity
from flasgger import swag_from
from database import *
from error_handle import *
import traceback
import pandas as pd
import requests
from utils.database import *
from utils.validators import *
from controller.auth_middleware import *
from constants.permission_code import *
from dotenv import load_dotenv
import json

# PHẦN NÀY CẦN CHỈNH LẠI KEY CỦA DATA LÚC TRẢ VỀ
# Tải các biến môi trường từ file .env
load_dotenv()

cnc_lock = Blueprint("cnc_lock", __name__, url_prefix="/api/v1/cnc_lock")

# Lock status
@cnc_lock.get('/lock_status')
@swag_from('../docs/cnc_lock/lock_status.yaml')
@token_required_and_permissions
def lock_status(role, permissions):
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
        id_permission = CNC_MANAGER_LOCK_VIEW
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
        
        # Get url from API_CNC_Control
        cnc_control_url = os.getenv('CNC_CONTROL_URL')
        url = f'{cnc_control_url}/CNC_Lock/lock_status'

        try:
            Req = requests.get(url)
            Req.raise_for_status()  # Kiểm tra lỗi HTTP status code
            
            ret = json.loads(Req.text)

            if ret['status']:
                lowered_data = [{k.lower(): v for k, v in d.items()} for d in ret['data']]
                return jsonify(lowered_data), HTTP_200_OK
            else:
                return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
        except requests.exceptions.RequestException as e:
            print(f"An error occurred: {e}")
            ret = {
                'status':False,
                'message': str(e)
            }
            return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    except Exception as e:
        ret = {
            'status':False,
            'message':'Get status list failed!'
        }
        Systemp_log(traceback.format_exc(), "get_lock_status").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

# CNC Lock
@cnc_lock.post('/lock')
@swag_from('../docs/cnc_lock/lock.yaml')
@token_required_and_permissions
def cnc_lock_func(role, permissions):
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
        id_permission = CNC_MANAGER_LOCK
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
        
        # Get line, machine, product, note, lock from request
        line = request.json["line"]
        machine = request.json["machine"]
        product = request.json["product"]
        note = request.json["note"]
        lock = request.json["lock"]

        payload = {
            'line': line,
            'machine': machine,
            'product': product,
            'note': note,
            'lock': lock
        }

        # Get url from API_CNC_Control
        cnc_control_url = os.getenv('CNC_CONTROL_URL')
        url = f'{cnc_control_url}/CNC_Lock/CNClock'

        try:
            Req = requests.post(url, json=payload)
            Req.raise_for_status()  # Kiểm tra lỗi HTTP status code
            
            ret = json.loads(Req.text)
            if ret['status']:
                return jsonify(ret), HTTP_200_OK
            else:
                return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
        except requests.exceptions.RequestException as e:
            print(f"An error occurred: {e}")
            ret = {
                'status':False,
                'message': str(e)
            }
            return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    except Exception as e:
        ret = {
            'status':False,
            'message':'CNC lock failed!'
        }
        Systemp_log(traceback.format_exc(), "cnc_lock").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

# CNC Unlock
@cnc_lock.post('/unlock')
@swag_from('../docs/cnc_lock/unlock.yaml')
@token_required_and_permissions
def cnc_unlock(role, permissions):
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
        
        # Get line, machine, product, note, lock from request
        line = request.json["line"]
        machine = request.json["machine"]
        product = request.json["product"]
        note = request.json["note"]
        lock = request.json["lock"]

        payload = {
            'line': line,
            'machine': machine,
            'product': product,
            'note': note,
            'lock': lock
        }

        # Get url from API_CNC_Control
        cnc_control_url = os.getenv('CNC_CONTROL_URL')
        url = f'{cnc_control_url}/CNC_Lock/CNCunlock'

        try:
            Req = requests.post(url, json=payload)
            Req.raise_for_status()  # Kiểm tra lỗi HTTP status code
            
            ret = json.loads(Req.text)
            if ret['status']:
                return jsonify(ret), HTTP_200_OK
            else:
                return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
        except requests.exceptions.RequestException as e:
            print(f"An error occurred: {e}")
            ret = {
                'status':False,
                'message': str(e)
            }
            return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    except Exception as e:
        ret = {
            'status':False,
            'message':'CNC unlock failed!'
        }
        Systemp_log(traceback.format_exc(), "cnc_unlock").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

# CNC Temp Unlock
@cnc_lock.post('/temp_unlock')
@swag_from('../docs/cnc_lock/temp_unlock.yaml')
@token_required_and_permissions
def cnc_temp_unlock(role, permissions):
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
        
        # Get line, machine, product, note, lock from request
        line = request.json["line"]
        machine = request.json["machine"]
        product = request.json["product"]
        note = request.json["note"]

        payload = {
            'line': line,
            'machine': machine,
            'product': product,
            'note': note
        }

        # Get url from API_CNC_Control
        cnc_control_url = os.getenv('CNC_CONTROL_URL')
        url = f'{cnc_control_url}/CNC_Lock/CNCtempunlock'

        try:
            Req = requests.post(url, json=payload)
            Req.raise_for_status()  # Kiểm tra lỗi HTTP status code
            
            ret = json.loads(Req.text)
            if ret['status']:
                return jsonify(ret), HTTP_200_OK
            else:
                return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
        except requests.exceptions.RequestException as e:
            print(f"An error occurred: {e}")
            ret = {
                'status':False,
                'message': str(e)
            }
            return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    except Exception as e:
        ret = {
            'status':False,
            'message':'CNC temp unlock failed!'
        }
        Systemp_log(traceback.format_exc(), "cnc_temp_unlock").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

# History
@cnc_lock.post('/lock_log')
@swag_from('../docs/cnc_lock/lock_log.yaml')
@token_required_and_permissions
def get_lock_log(role, permissions):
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
        id_permission = CNC_MANAGER_LOCK_LOG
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
        
        # Get datetime_start and datetime_end from request
        datetime_start = request.json["datetime-start"]
        datetime_end = request.json["datetime-end"]

        payload = {
            'timestart': datetime_start,
            'timeend': datetime_end
        }

        # Get url from API_CNC_Control
        cnc_control_url = os.getenv('CNC_CONTROL_URL')
        url = f'{cnc_control_url}/CMMplan/lock_log'

        try:
            Req = requests.post(url, json=payload)
            Req.raise_for_status()  # Kiểm tra lỗi HTTP status code
            
            ret = json.loads(Req.text)
            if ret['status']:
                lowered_data = [{k.lower().replace('_', '-'): v for k, v in d.items()} for d in ret['data']]
                return jsonify(lowered_data), HTTP_200_OK
            else:
                return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
        except requests.exceptions.RequestException as e:
            print(f"An error occurred: {e}")
            ret = {
                'status':False,
                'message': str(e)
            }
            return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    except Exception as e:
        ret = {
            'status':False,
            'message':'Get lock log failed!'
        }
        Systemp_log(traceback.format_exc(), "get_history").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()