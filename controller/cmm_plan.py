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

cmm_plan = Blueprint("cmm_plan", __name__, url_prefix="/api/v1/cmm_plan")

# Statuses
@cmm_plan.get('/statuses')
@swag_from('../docs/cmm_plan/statuses.yaml')
@token_required_and_permissions
def get_statuses(role, permissions):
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
        id_permission = QC_STATUS_VIEW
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
        url = f'{cnc_control_url}/CMMplan/statuslist'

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
        Systemp_log(traceback.format_exc(), "get_statuses").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

# Plans
@cmm_plan.get('/plans')
@swag_from('../docs/cmm_plan/plans.yaml')
@token_required_and_permissions
def get_plans(role, permissions):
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
        id_permission = QC_STATUS_VIEW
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
        url = f'{cnc_control_url}/CMMplan/plan'

        try:
            Req = requests.get(url)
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
            'message':'Get status list failed!'
        }
        Systemp_log(traceback.format_exc(), "get_plans").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

# History
@cmm_plan.post('/history')
@swag_from('../docs/cmm_plan/history.yaml')
@token_required_and_permissions
def get_history(role, permissions):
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
        id_permission = QC_HISTORY_VIEW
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
        url = f'{cnc_control_url}/CMMplan/history'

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
            'message':'Get history failed!'
        }
        Systemp_log(traceback.format_exc(), "get_history").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

# Update status
@cmm_plan.put('/update_status')
@swag_from('../docs/cmm_plan/update_status.yaml')
@token_required_and_permissions
def update_status(role, permissions):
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
        id_permission = QC_STATUS_CHANGE_STATUS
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
        machine = request.json["machine"]
        line = request.json["line"]
        status = request.json["status"]

        payload = {
            'machine': machine,
            'line': line,
            'status': status
        }

        # Get url from API_CNC_Control
        cnc_control_url = os.getenv('CNC_CONTROL_URL')
        url = f'{cnc_control_url}/CMMplan/updatestatus'

        try:
            Req = requests.put(url, json=payload)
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
            'message':'Update status failed!'
        }
        Systemp_log(traceback.format_exc(), "update_status").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

# Update sample delivery
@cmm_plan.put('/update_sample_delivery')
@swag_from('../docs/cmm_plan/update_sample_delivery.yaml')
@token_required_and_permissions
def update_sample_delivery(role, permissions):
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
        id_permission = QC_STATUS_COMFIRM_SAMPLE_DELIVERY_TIME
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
        
        # Get machine, line, status, note from request
        machine = request.json["machine"]
        line = request.json["line"]
        status = request.json["status"]
        note = request.json['note']

        payload = {
            'machine': machine,
            'line': line,
            'status': status,
            'note': note
        }

        # Get url from API_CNC_Control
        cnc_control_url = os.getenv('CNC_CONTROL_URL')
        url = f'{cnc_control_url}/CMMplan/update_sample_delivery'

        try:
            Req = requests.put(url, json=payload)
            Req.raise_for_status()  # Kiểm tra lỗi HTTP status code
            
            ret = json.loads(Req.text)
            if ret['status']:
                return jsonify(ret), HTTP_200_OK
            elif ret['message'] == 'Not Found Machine':
                return jsonify(ret), HTTP_404_NOT_FOUND
            elif ret['message'] in ['Require Error Note', 'Require New Status']:
                return jsonify(ret), HTTP_400_BAD_REQUEST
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
            'message':'Update sample delivery failed!'
        }
        Systemp_log(traceback.format_exc(), "update_sample_delivery").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

# Check
@cmm_plan.post('/check')
@swag_from('../docs/cmm_plan/check.yaml')
def check_plan():
    try:
        # Create connection
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Get datetime_start and datetime_end from request
        product = request.json["product"]
        line = request.json["line"]

        payload = {
            'product': product,
            'line': line
        }

        # Get url from API_CNC_Control
        cnc_control_url = os.getenv('CNC_CONTROL_URL')
        url = f'{cnc_control_url}/CMMplan/checkplan'

        try:
            Req = requests.post(url, json=payload)
            Req.raise_for_status()  # Kiểm tra lỗi HTTP status code
            
            ret = json.loads(Req.text)
            if ret['status']:
                return jsonify(ret), HTTP_200_OK
            elif ret['data'] == "":
                return jsonify(ret), HTTP_404_NOT_FOUND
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
            'message':'Check plan failed!'
        }
        Systemp_log(traceback.format_exc(), "check_plan").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

# Update cmm checking
@cmm_plan.put('/update_cmm_checking')
@swag_from('../docs/cmm_plan/update_cmm_checking.yaml')
def update_cmm_checking():
    try:
        # Create connection
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Get machine, line, status, note from request
        machine = request.json["machine"]
        line = request.json["line"]
        result = request.json["result"]
        note = request.json['note']

        payload = {
            'machine': machine,
            'line': line,
            'result': result,
            'note': note
        }

        # Get url from API_CNC_Control
        cnc_control_url = os.getenv('CNC_CONTROL_URL')
        url = f'{cnc_control_url}/CMMplan/update_cmm_checking'

        try:
            Req = requests.put(url, json=payload)
            Req.raise_for_status()  # Kiểm tra lỗi HTTP status code
            
            ret = json.loads(Req.text)
            if ret['status']:
                return jsonify(ret), HTTP_200_OK
            elif ret['message'] == 'Not Found Machine':
                return jsonify(ret), HTTP_404_NOT_FOUND
            elif ret['message'] in ['Require Error Note', 'Error Machine Status']:
                return jsonify(ret), HTTP_400_BAD_REQUEST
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
            'message':'Update cmm checking failed!'
        }
        Systemp_log(traceback.format_exc(), "update_cmm_checking").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

# OI
# Import data
@cmm_plan.post('/import_data')
@swag_from('../docs/cmm_plan/import_data.yaml')
@token_required_and_permissions
def import_data(role, permissions):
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
        id_permission = QC_STATUS_IMPORT_DATA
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
        uploaded_file = request.files["data"]
        username = request.json["username"]

        payload = {
            'data': uploaded_file,
            'username': username
        }

        # Get url from API_CNC_Control
        cnc_control_url = os.getenv('CNC_CONTROL_URL')
        url = f'{cnc_control_url}/cmm_plan/import_data'

        try:
            Req = requests.post(url, json=payload)
            Req.raise_for_status()  # Kiểm tra lỗi HTTP status code
            
            ret = json.loads(Req.text)
            if ret['status']:
                return jsonify(ret), HTTP_200_OK
            elif ret['data'] in ["No file part", "The file name is not in the correct format!"]:
                return jsonify(ret), HTTP_400_BAD_REQUEST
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
            'message':'Import manual measurement parameters failed!'
        }
        Systemp_log(traceback.format_exc(), "import_parameters_data").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

# Get parameters for save/update/delete paremeters form (by measurement type)
@cmm_plan.get('/parameters/<string:product>/<string:measurement_type>')
@swag_from('../docs/cmm_plan/get_manual_measurement_parameters.yaml')
@token_required_and_permissions
def get_manual_measurement_parameters(role, permissions, product, measurement_type):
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
        id_permission = QC_STATUS_IMPORT_DATA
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
        url = f'{cnc_control_url}/cmm_plan/parameters/{product}/{measurement_type}'

        try:
            Req = requests.get(url)
            Req.raise_for_status()  # Kiểm tra lỗi HTTP status code
            
            ret = json.loads(Req.text)
            if ret['status']:
                lowered_data = [{k.lower().replace('_', '-'): v for k, v in d.items()} for d in ret['data']]
                return jsonify(lowered_data), HTTP_200_OK
            elif ret['data'] == 'This product has no parameters yet!':
                return jsonify(ret), HTTP_400_BAD_REQUEST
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
            'message':'Get parameters failed!'
        }
        Systemp_log(traceback.format_exc(), "get_manual_measurement_parameters_by_measurement_type").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

# Get parameters by version
@cmm_plan.get('/parameters/history/<string:product>/<string:version>')
@swag_from('../docs/cmm_plan/get_form_history.yaml')
@token_required_and_permissions
def get_form_history(role, permissions, product, version):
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
        id_permission = QC_STATUS_IMPORT_DATA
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
        url = f'{cnc_control_url}/cmm_plan/parameters/history/{product}/{version}'

        try:
            Req = requests.get(url)
            Req.raise_for_status()  # Kiểm tra lỗi HTTP status code
            
            ret = json.loads(Req.text)
            if ret['status']:
                return jsonify(ret), HTTP_200_OK
            elif ret['data'] == 'This product has no parameters yet!':
                return jsonify(ret), HTTP_400_BAD_REQUEST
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
            'message':'Get parameters by version failed!'
        }
        Systemp_log(traceback.format_exc(), "get_manual_measurement_parameters_by_version").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

# Get parameters by version
@cmm_plan.get('/form_infors')
@swag_from('../docs/cmm_plan/get_form_informations.yaml')
def get_form_informations():
    try:
        # Create connection
        conn = get_db_connection()
        cursor = conn.cursor()

        # Get url from API_CNC_Control
        cnc_control_url = os.getenv('CNC_CONTROL_URL')
        url = f'{cnc_control_url}/cmm_plan/form_infors'

        try:
            Req = requests.get(url)
            Req.raise_for_status()  # Kiểm tra lỗi HTTP status code
            
            ret = json.loads(Req.text)
            if ret['status']:
                return jsonify(ret), HTTP_200_OK
            elif ret['data'] == 'Not Exist Data':
                return jsonify(ret), HTTP_400_BAD_REQUEST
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
            'message':'Get form informations failed!'
        }
        Systemp_log(traceback.format_exc(), "form_infors").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

# CHƯA SỬA TRẢ VỀ ĐƯỢC, NÀO TEST ĐƯỢC THÌ MỚI SỬA KEY TRẢ VỀ LÀ KEBAB CASE ĐƯỢC
# Get realtime data
@cmm_plan.get('/realtime/<string:machine>/<string:line>/<string:product>/<string:status>/<string:measurement_type>')
@swag_from('../docs/cmm_plan/get_cmm_plan_realtime.yaml')
@token_required_and_permissions
def get_cmm_plan_realtime(role, permissions, machine, line, product, status, measurement_type):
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
        id_permission = QC_STATUS_SAVE_OI_RESULT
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
        url = f'{cnc_control_url}/cmm_plan/realtime/{machine}/{line}/{product}/{status}/{measurement_type}'

        try:
            Req = requests.get(url)
            Req.raise_for_status()  # Kiểm tra lỗi HTTP status code
            
            ret = json.loads(Req.text)
            if ret['status']:
                return jsonify(ret), HTTP_200_OK
            elif ret['data'] == 'This product has no parameters yet!':
                return jsonify(ret), HTTP_400_BAD_REQUEST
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
            'message':'Get cmm data temp failed!'
        }
        Systemp_log(traceback.format_exc(), "get_cmm_plan_realtime").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

# Update realtime data
@cmm_plan.post('/update_realtime')
@swag_from('../docs/cmm_plan/update_realtime_data.yaml')
@token_required_and_permissions
def update_realtime_data(role, permissions):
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
        id_permission = QC_STATUS_SAVE_OI_RESULT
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

        # Lấy dữ liệu từ payload
        status = request.json['status']
        measurement_type = request.json['measurement-type']
        machine = request.json['machine']
        line = request.json['line']
        product = request.json['product']
        num_draw_data = request.json['num-draw-data']

        payload = {
            'status': status,
            'measurement_type': measurement_type,
            'machine': machine,
            'line': line,
            'product': product,
            'num_draw_data': num_draw_data
        }

        # Get url from API_CNC_Control
        cnc_control_url = os.getenv('CNC_CONTROL_URL')
        url = f'{cnc_control_url}/cmm_plan/update_realtime_data'

        try:
            Req = requests.post(url, json=payload)
            Req.raise_for_status()  # Kiểm tra lỗi HTTP status code
            
            ret = json.loads(Req.text)
            if ret['status']:
                return jsonify(ret), HTTP_200_OK
            elif ret['data'] == 'This product has no parameters yet!':
                return jsonify(ret), HTTP_400_BAD_REQUEST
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
            'message':'Save cmm plan realtime data failed!'
        }
        Systemp_log(traceback.format_exc(), "save_cmm_plan_realtime_data").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

# Check task input data
@cmm_plan.post('/task_check')
@swag_from('../docs/cmm_plan/check_task_inputs.yaml')
@token_required_and_permissions
def check_task_inputs(role, permissions):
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
        id_permission = QC_STATUS_SAVE_OI_RESULT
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

        # Lấy dữ liệu từ payload
        product = request.json['product']
        line = request.json['line']
        machine = request.json['machine']
        numdraw_data = request.json['num-draw-data']

        payload = {
            'machine': machine,
            'line': line,
            'product': product,
            'num_draw_data': numdraw_data
        }

        # Get url from API_CNC_Control
        cnc_control_url = os.getenv('CNC_CONTROL_URL')
        url = f'{cnc_control_url}/cmm_plan/task_check'

        try:
            Req = requests.post(url, json=payload)
            Req.raise_for_status()  # Kiểm tra lỗi HTTP status code
            
            ret = json.loads(Req.text)
            if ret['status']:
                return jsonify(ret), HTTP_200_OK
            elif ret['data'] == 'This product has no parameters data to check!':
                return jsonify(ret), HTTP_400_BAD_REQUEST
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
            'message':'Check task input failed!'
        }
        Systemp_log(traceback.format_exc(), "check_task_inputs").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

# Save data
@cmm_plan.post('/save_data')
@swag_from('../docs/cmm_plan/save_cmm_data.yaml')
@token_required_and_permissions
def save_cmm_data(role, permissions):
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
        id_permission = QC_STATUS_SAVE_OI_RESULT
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

        # Lấy dữ liệu từ payload
        machine = request.json['machine']
        product = request.json['product']
        line = request.json['line']
        status = request.json['status']
        time_save = request.json['time-save']
        result = request.json['final-result']
        note = request.json['note']

        payload = {
            'machine': machine,
            'line': line,
            'product': product,
            'status': status,
            'time_save': time_save,
            'final_result': result,
            'note': note
        }

        # Get url from API_CNC_Control
        cnc_control_url = os.getenv('CNC_CONTROL_URL')
        url = f'{cnc_control_url}/cmm_plan/save_cmm_data'

        try:
            Req = requests.post(url, json=payload)
            Req.raise_for_status()  # Kiểm tra lỗi HTTP status code
            
            ret = json.loads(Req.text)
            if ret['status']:
                return jsonify(ret), HTTP_200_OK
            elif ret['data'] == 'This product has no parameters data to check!':
                return jsonify(ret), HTTP_400_BAD_REQUEST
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
            'message':'Save cmm plan OI data failed!'
        }
        Systemp_log(traceback.format_exc(), "save_data_OI").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

# CMM Plan - CURD
# Save data
@cmm_plan.post('')
@swag_from('../docs/cmm_plan/add.yaml')
@token_required_and_permissions
def add(role, permissions):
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
        id_permission = QC_STATUS_ADD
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

        # Lấy dữ liệu từ payload
        machine = request.json['machine']
        line = request.json['line']
        position = request.json['position']
        product = request.json['product']
        inspection_frequency = request.json['frequency']

        payload = {
            'machine': machine,
            'line': line,
            'position': position,
            'product': product,
            'frequency': inspection_frequency
        }

        # Get url from API_CNC_Control
        cnc_control_url = os.getenv('CNC_CONTROL_URL')
        url = f'{cnc_control_url}/cmm_plan'

        try:
            Req = requests.post(url, json=payload)
            Req.raise_for_status()  # Kiểm tra lỗi HTTP status code
            
            ret = json.loads(Req.text)
            if ret['status']:
                return jsonify(ret), HTTP_201_CREATED
            elif ret['data'] == 'This CMM Plan already exists!':
                return jsonify(ret), HTTP_400_BAD_REQUEST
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
            'message':'Create new CMM Plan failed!'
        }
        Systemp_log(traceback.format_exc(), "add_new_cmm_plan").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

# Update data
@cmm_plan.put('')
@swag_from('../docs/cmm_plan/update.yaml')
@token_required_and_permissions
def update(role, permissions):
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
        id_permission = QC_STATUS_UPDATE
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

        # Lấy dữ liệu từ payload
        machine = request.json['machine']
        line = request.json['line']
        position = request.json['position']
        product = request.json['product']
        inspection_frequency = request.json['frequency']

        payload = {
            'machine': machine,
            'line': line,
            'position': position,
            'product': product,
            'frequency': inspection_frequency
        }

        # Get url from API_CNC_Control
        cnc_control_url = os.getenv('CNC_CONTROL_URL')
        url = f'{cnc_control_url}/cmm_plan'

        try:
            Req = requests.put(url, json=payload)
            Req.raise_for_status()  # Kiểm tra lỗi HTTP status code
            
            ret = json.loads(Req.text)
            if ret['status']:
                return jsonify(ret), HTTP_200_OK
            elif ret['data'] == 'This CMM Plan already exists!':
                return jsonify(ret), HTTP_400_BAD_REQUEST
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
            'message':'Update CMM Plan failed!'
        }
        Systemp_log(traceback.format_exc(), "update_a_cmm_plan").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

# Delete data
@cmm_plan.delete('/<string:machine>/<string:line>')
@swag_from('../docs/cmm_plan/delete.yaml')
@token_required_and_permissions
def delete(role, permissions, machine, line):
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
        id_permission = QC_STATUS_DELETE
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
        url = f'{cnc_control_url}/cmm_plan/{machine}/{line}'

        try:
            Req = requests.delete(url)
            Req.raise_for_status()  # Kiểm tra lỗi HTTP status code
            
            ret = json.loads(Req.text)
            if ret['status']:
                return jsonify(ret), HTTP_200_OK
            elif ret['data'] in ['This CMM Plan already exists!', 'Only CMM Plans has status not is M.001, First Piece, Locked are allowed to be deleted!']:
                return jsonify(ret), HTTP_400_BAD_REQUEST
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
            'message':'Delete CMM Plan failed!'
        }
        Systemp_log(traceback.format_exc(), "delete_a_cmm_plan").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

# Get detail data
@cmm_plan.get('/detail/<string:dmc>')
@swag_from('../docs/cmm_plan/get_cmm_plan_detail.yaml')
@token_required_and_permissions
def get_cmm_plan_detail(role, permissions, dmc):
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
        id_permission = QC_STATUS_VIEW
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
        url = f'{cnc_control_url}/cmm_plan/{dmc}'

        try:
            Req = requests.get(url)
            Req.raise_for_status()  # Kiểm tra lỗi HTTP status code
            
            ret = json.loads(Req.text)
            if ret['status']:
                return jsonify(ret), HTTP_200_OK
            elif ret['data'] == 'No data exists!':
                return jsonify(ret), HTTP_400_BAD_REQUEST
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
            'message':'Get CMM Plan detail failed!'
        }
        Systemp_log(traceback.format_exc(), "delete_a_cmm_plan").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()