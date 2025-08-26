from os import access
from constants.http_status_code import HTTP_200_OK, HTTP_201_CREATED, HTTP_400_BAD_REQUEST, HTTP_401_UNAUTHORIZED, HTTP_409_CONFLICT, HTTP_500_INTERNAL_SERVER_ERROR
from flask import Blueprint, request, jsonify, current_app, session
from flask import *
from werkzeug.security import check_password_hash, generate_password_hash
from flask_jwt_extended import jwt_required, create_access_token, create_refresh_token, get_jwt_identity
from flasgger import swag_from
from database import *
from error_handle import *
import bcrypt
import jwt
import traceback
from controller.auth_middleware import *
from utils.database import *
from constants.permission_code import *

users = Blueprint("users", __name__, url_prefix="/api/v1/users")

# Validate functions
def check_exist(username):
    conn = None
    cursor = None
    try:
        # Create connection
        conn = get_db_connection()
        cursor = conn.cursor()

        query = "SELECT * FROM [KnifeCNCSystem].[dbo].[User_Account] WHERE Username = '" +username+ "'"
        
        cursor.execute(query)
        user_list =  cursor.fetchall()

        if len(user_list) > 0:
            return True
        return False
    except Exception as e:
        print(f"Error: {e}")
        return False    
    finally:
        # Ensuring conn and cursor always close
        if cursor:
            cursor.close()
        if conn:
            conn.close()

def add_user(username, password, display_name):
    conn = None
    cursor = None
    try:
        # Create connection
        conn = get_db_connection()
        cursor = conn.cursor()

        query = "INSERT INTO [KnifeCNCSystem].[dbo].[User_Account](Username, DisplayName, HashPassword, Role) VALUES('"+username+"', N'"+display_name+"', '"+password+"', 0)"
        
        cursor.execute(query)
        conn.commit()

        return True
    except Exception as e:
        print(f"Error: {e}")
        return False 
    finally:
        # Ensuring conn and cursor always close
        if cursor:
            cursor.close()
        if conn:
            conn.close()

# CREATE
@users.post("")
@swag_from("../docs/users/create.yaml")
@token_required_and_permissions
def create_user(role, permissions):
    try:
        # Create connection
        conn = get_db_connection()
        cursor = conn.cursor()

        # Check xem có phải Manager không?
        if role < 9000:
            ret = {
                'status':False,
                'message':'Sorry, permission denied!'
            }
            return jsonify(ret), HTTP_403_FORBIDDEN

        # Check xem có permission không?
        id_permission = MANAGE_USERS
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
        
        username = request.json['username']
        display_name = request.json['display-name']

        if check_exist(username):
            ret = {
                    'status': False,
                    'message':'This username already exists!'
                }
            return jsonify(ret), HTTP_400_BAD_REQUEST

        # Converting password to array of bytes 
        bytes = request.json["password"].encode('utf-8') 

        # Generating the salt 
        salt = bcrypt.gensalt() 
        
        # Hashing the password 
        hash_password = bcrypt.hashpw(bytes, salt)

        if add_user(username, hash_password.decode('utf-8'), display_name):
            ret = {
                    'status': True,
                    'message':'Register new account successfully!'
                }
            return jsonify(ret), HTTP_201_CREATED
        
        ret = {
                'status': False,
                'message':'Register new account failed!'
            }
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    
    except Exception as e:
        ret = {
            'status': False,
            'message': str(e)
        }
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        # Ensuring conn and cursor always close
        if cursor:
            cursor.close()
        if conn:
            conn.close()

# READ
@users.get("")
@swag_from("../docs/users/users_infor.yaml")
@token_required_and_permissions
def get_users_infor(role, permissions):
    try:
        # Create connection
        conn = get_db_connection()
        cursor = conn.cursor()

        # Check xem có phải Manager không?
        if role < 9000:
            ret = {
                'status':False,
                'message':'Sorry, permission denied!'
            }
            return jsonify(ret), HTTP_403_FORBIDDEN

        # Check xem có permission không?
        id_permission = MANAGE_USERS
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
        
        cursor.execute("select Username, DisplayName, Role from [KnifeCNCSystem].[dbo].[User_Account]")
        all_users = cursor.fetchall()
        
        # If data from query is empty
        if is_query_result_empty(all_users):
            ret = {
                'status':False,
                'message':'Not exist data!'
            }
            return jsonify(ret), HTTP_400_BAD_REQUEST
        
        ret = {
                'status':True,
                'message':'Get users information successfully!',
                'data':[]
            }
        
        # Elif data from query is not empty
        for item in all_users:
            ret['data'].append({
                'username':item[0].strip(),
                'display-name':item[1],
                'role':item[2]
            })

        return jsonify(ret), HTTP_200_OK
    except Exception as e:
        ret = {
            'status': False,
            'message': str(e)
        }
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

# UPDATE
@users.put("")
@swag_from("../docs/users/update.yaml")
@token_required_and_permissions
def update_user(role, permissions):
    try:
        # Create connection
        conn = get_db_connection()
        cursor = conn.cursor()

        # Check xem có phải Manager không?
        if role < 9000:
            ret = {
                'status':False,
                'message':'Sorry, permission denied!'
            }
            return jsonify(ret), HTTP_403_FORBIDDEN

        # Check xem có permission không?
        id_permission = MANAGE_USERS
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
        
        username = request.json['username']
        display_name = request.json['display-name']
        role = request.json['role']

        if not check_exist(username):
            ret = {
                    'status': False,
                    'message':'This username not exists!'
                }
            return jsonify(ret), HTTP_400_BAD_REQUEST

        cursor.execute("update [KnifeCNCSystem].[dbo].[User_Account] set DisplayName = N'"+ display_name +"', Role = '"+ str(role) +"' where Username = '"+ username +"'")
        conn.commit()

        ret = {
                'status': True,
                'message':'Update user information successfully!',
                'data': {'userName': username, 'displayName': display_name, 'role': role}
            }

        return jsonify(ret), HTTP_200_OK
    except Exception as e:
        ret = {
            'status': False,
            'message': str(e)
        }
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

# DELETE
@users.delete("/<string:username>")
@swag_from("../docs/users/delete.yaml")
@token_required_and_permissions
def delete(role, permissions, username):
    try:
        # Create connection
        conn = get_db_connection()
        cursor = conn.cursor()

        # Check xem có phải Manager không?
        if role < 9000:
            ret = {
                'status':False,
                'message':'Sorry, permission denied!'
            }
            return jsonify(ret), HTTP_403_FORBIDDEN

        # Check xem có permission không?
        id_permission = MANAGE_USERS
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
        
        if not check_exist(username):
            ret = {
                    'status': False,
                    'message':'This username not exists!'
                }
            return jsonify(ret), HTTP_400_BAD_REQUEST

        cursor.execute("delete from [KnifeCNCSystem].[dbo].[User_Account] where Username = '"+ username +"'")
        conn.commit()

        ret = {
                'status': True,
                'message':'Delete user successfully!'
            }
        return jsonify(ret), HTTP_200_OK
    except Exception as e:
        ret = {
            'status': False,
            'message': str(e)
        }
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

# LOGIN
@users.post("/login")
@swag_from("../docs/users/login.yaml")
def login():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        # Processing inputs
        username = request.json["username"]

        if not check_exist(username):
            ret = {
                    'status': False,
                    'message':'This username not exists!'
                }
            return jsonify(ret), HTTP_400_BAD_REQUEST
        
        try:
            # Encoding user password 
            hash_password = request.json["password"].encode('utf-8')
        except Exception as e:
            ret = {
                'status': False,
                'message': str(e)
            }
            return jsonify(ret), HTTP_400_BAD_REQUEST

        # từ username lấy lên hashword từ database
        print("select DisplayName, HashPassword, Role from [KnifeCNCSystem].[dbo].[User_Account] where Username = '"+ username +"'")
        cursor.execute("select DisplayName, HashPassword, Role from [KnifeCNCSystem].[dbo].[User_Account] where Username = '"+ username +"'")
        hash_pw_role = cursor.fetchone()

        if is_query_result_empty(hash_pw_role):
            ret = {
                    'status':False,
                    'message':'Username or password is incorrect!'
                }
            return jsonify(ret), HTTP_400_BAD_REQUEST 

        # Checking password
        result = bcrypt.checkpw(hash_password, hash_pw_role[1].encode('utf-8'))

        if result:
            session['logged_in'] = True
            
            # if check password successfully -> get permissions
            cursor.execute("select RoleName, Permissions from [KnifeCNCSystem].[dbo].[Permission_Users] where Role = '"+str(hash_pw_role[2])+"'")
            permissions = cursor.fetchone()

            token = jwt.encode({
                'username': username,
                'role': hash_pw_role[2],
                'role-name': permissions[0].strip(),
                'display-name': hash_pw_role[0],
                'expiration': (datetime.datetime.now() + datetime.timedelta(hours=12)).timestamp(),
                'permissions': permissions[1].strip()
            }, current_app.config['SECRET_KEY'], algorithm="HS256")

            # Lưu token vào Redis
            redis_client.set(username, token)
            
            print(token)

            ret = {
                    'status': True,
                    'message':'Login successfully!',
                    'data': token
                }
            
            return jsonify(ret), HTTP_200_OK

        return jsonify({
                        'status':False,
                        'message':'Username or password is incorrect!'
                        }), HTTP_401_UNAUTHORIZED 
    except Exception as e:
        ret = {
            'status': False,
            'message': str(e)
        }
        Systemp_log(traceback.format_exc(), "login").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()
    
# LOGOUT
@users.post("/logout")
@swag_from("../docs/users/logout.yaml")
def logout():
    try:
        token = request.headers.get('Authorization')
        if not token:
            return jsonify({'message': 'Token is missing!'}), HTTP_401_UNAUTHORIZED

        # Giải mã token để lấy username
        decoded_token = jwt.decode(token, current_app.config['SECRET_KEY'], algorithms=["HS256"])
        username = decoded_token['user']

        # Xóa token từ Redis
        redis_client.delete(username)

        # Xóa session
        session.pop('logged_in', None)

        ret = {
            'status': True,
            'message': 'Logout successfully!'
        }
        return jsonify(ret), HTTP_200_OK

    except Exception as e:
        ret = {
            'status': False,
            'message': str(e)
        }
        Systemp_log(traceback.format_exc(), "logout").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR