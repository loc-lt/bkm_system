from constants.http_status_code import *
from flask import Blueprint, app, request, jsonify, send_file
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
import os
from io import BytesIO

# PHẦN NÀY CẦN CHỈNH LẠI KEY CỦA DATA LÚC TRẢ VỀ
# Tải các biến môi trường từ file .env
load_dotenv()

nfc = Blueprint("nfc", __name__, url_prefix="/api/v1/nfc")

# remind today
@nfc.get('/remind_today')
@swag_from('../docs/nfc/remind_today.yaml')
@token_required_and_permissions
def get_remind_today(role, permissions):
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
        id_permission = NFC_STATUS_VIEW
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
        nfc_url = os.getenv('NFC_URL')
        url = f'{nfc_url}/reminder_today'

        try:
            Req = requests.get(url)
            Req.raise_for_status()  # Kiểm tra lỗi HTTP status code
            
            res = json.loads(Req.text)

            ret = {
                'status': True,
                'message': 'Get remind today data successfully!',
                'data': res['data']
            }
            if Req.status_code == 200:
                return jsonify(ret), HTTP_200_OK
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
            'message':'Get remind today data failed!'
        }
        Systemp_log(traceback.format_exc(), "get_remind_today_data").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

# remind late
@nfc.get('/remind_late')
@swag_from('../docs/nfc/remind_late.yaml')
@token_required_and_permissions
def get_remind_late(role, permissions):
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
        id_permission = NFC_STATUS_VIEW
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
        nfc_url = os.getenv('NFC_URL')
        url = f'{nfc_url}/remind_late'

        try:
            Req = requests.get(url)
            Req.raise_for_status()  # Kiểm tra lỗi HTTP status code
            
            res = json.loads(Req.text)

            ret = {
                'status': True,
                'message': 'Get remind late data successfully!',
                'data': res['data']
            }
            if Req.status_code == 200:
                return jsonify(ret), HTTP_200_OK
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
            'message':'Get remind late data failed!'
        }
        Systemp_log(traceback.format_exc(), "get_remind_late_data").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

# history
@nfc.get('/history/date=<string:date>')
@swag_from('../docs/nfc/history.yaml')
@token_required_and_permissions
def get_history(role, permissions, date):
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
        id_permission = NFC_HISTORY_VIEW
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
        nfc_url = os.getenv('NFC_URL')
        url = f'{nfc_url}/history/date={date}'

        try:
            Req = requests.get(url)
            Req.raise_for_status()  # Kiểm tra lỗi HTTP status code
            
            res = json.loads(Req.text)

            ret = {
                'status': True,
                'message': 'Get nfc history data successfully!',
                'data': res['data']
            }
            if Req.status_code == 200:
                return jsonify(ret), HTTP_200_OK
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
            'message':'Get nfc history data failed!'
        }
        Systemp_log(traceback.format_exc(), "get_nfc_history_data").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

# load_image
@nfc.get('/image=<string:image>')
@swag_from('../docs/nfc/load_image.yaml')
@token_required_and_permissions
def load_image(role, permissions, image):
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
        id_permission = NFC_HISTORY_VIEW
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
        nfc_url = os.getenv('NFC_URL')
        url = f'{nfc_url}/image={image}'

        try:
            # Gửi request tới server để lấy ảnh
            response = requests.get(url)
            response.raise_for_status()  # Kiểm tra nếu có lỗi HTTP

            # Kiểm tra nếu response trả về thành công và có ảnh
            if response.status_code == 200 and response.content:
                # Sử dụng BytesIO để lưu ảnh vào bộ nhớ tạm thay vì lưu ra file
                img_io = BytesIO(response.content)
                img_io.seek(0)

                # Trả về ảnh cho client với send_file
                return send_file(img_io, mimetype='image/jpeg', as_attachment=False, download_name=f"{image}.jpg")
            else:
                return jsonify({'status': False, 'message': 'Image not found!'}), HTTP_404_NOT_FOUND
            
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
            'message':'Load image failed!'
        }
        Systemp_log(traceback.format_exc(), "load_image").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()