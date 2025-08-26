from os import access
from constants.http_status_code import *
from flask import Blueprint, app, request, jsonify
from werkzeug.security import check_password_hash, generate_password_hash
from flask_jwt_extended import jwt_required, create_access_token, create_refresh_token, get_jwt_identity
from flasgger import swag_from
from database import *
from error_handle import *
from controller.auth_middleware import *
from utils.database import *
from constants.permission_code import *
from constants.role_code import *

roles = Blueprint("roles", __name__, url_prefix="/api/v1/roles")

# GET
@roles.get('')
@swag_from('../docs/roles/roles.yaml')
@token_required_and_permissions
def get_roles(role, permissions):
    try:
        # Create connection
        conn = get_db_connection()
        cursor = conn.cursor()

        # Check xem có phải Developer không?
        if role < DEVELOPER:
            ret = {
                'status':False,
                'message':'Sorry, permission denied!'
            }
            return jsonify(ret), HTTP_403_FORBIDDEN

        # Check xem có permission không?
        id_permission = MANAGE_PERMISSIONS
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

        print("select * from [KnifeCNCSystem].[dbo].[Permission_Users]")
        cursor.execute("select * from [KnifeCNCSystem].[dbo].[Permission_Users]")
        all_records = cursor.fetchall()

        # If data from query is empty
        if is_query_result_empty(all_records):
            ret = {
                'status':False,
                'message':'Not exist any user!'
            }
            return jsonify(ret), HTTP_400_BAD_REQUEST
        
        # Elif data from query is not empty
        ret = {
                'status':True,
                'message':'Get all roles successfully!',
                'data':[]
            }
        
        for item in all_records:
            role, role_name, group, permissions = item
            ret['data'].append({
                'role':role,
                'role-name': role_name,
                'group': group,
                'permissions': permissions
            })

        ret['data'].sort(key = lambda item:item['role'], reverse=False)

        return jsonify(ret), HTTP_200_OK
    except Exception as e:
        ret = {
            'status':False,
            'message': str(e)
        }
        Systemp_log(traceback.format_exc(), "get_roles").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()
    
# Add new roles
@roles.post('')
@swag_from('../docs/roles/add.yaml')
@token_required_and_permissions
def add_new_role(role, permissions):
    try:
        # Create connection
        conn = get_db_connection()
        cursor = conn.cursor()

        # Check xem có phải Developer không?
        if role < DEVELOPER:
            ret = {
                'status':False,
                'message':'Sorry, permission denied!'
            }
            return jsonify(ret), HTTP_403_FORBIDDEN

        # Check xem có permission không?
        id_permission = MANAGE_PERMISSIONS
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

        roleName = request.json['role-name']
        group = request.json['group']

        # Check if role name is duplicated
        cursor.execute("select * from [KnifeCNCSystem].[dbo].[Permission_Users] where RoleName = '" + roleName + "'")
        count_record_dups = cursor.fetchall()

        if len(count_record_dups) > 0:
            return jsonify({
                        'status':False,
                        'message':'This role already exists!'
                    }), HTTP_400_BAD_REQUEST

        # Get biggest id in permission user table
        print("select top(1) Role from [KnifeCNCSystem].[dbo].[Permission_Users] where [Group] = '"+ group +"' order by Role desc")
        cursor.execute("select top(1) Role from [KnifeCNCSystem].[dbo].[Permission_Users] where [Group] = '"+ group +"' order by Role desc")
        biggest_id = cursor.fetchone()

        if biggest_id is None or len(biggest_id) == 0:
            biggest_id = [0]
        biggest_id = biggest_id[0]
        
        cursor.execute("insert into [KnifeCNCSystem].[dbo].[Permission_Users] values (?,?,?,?)",
                        str(biggest_id + 1),
                        roleName,
                        group,
                        None)
        
        # Commit
        conn.commit()

        # If add new permission is ok
        ret = {
            'status':True,
            'message':'Add new role successfully!',
            'data': []
        }

        # show all permission after add a new
        cursor.execute("select * from [KnifeCNCSystem].[dbo].[Permission_Users]")
        role_name_updated = cursor.fetchall()

        for item in role_name_updated:
            id, role_name, group, permissions = item
            ret['data'].append({
                'role':id,
                'role-name': role_name,
                'group': group,
                'permissions': permissions
            })

        ret['data'].sort(key=lambda item:item['role'], reverse=False)

        return jsonify(ret), HTTP_201_CREATED
    except Exception as e:
        ret = {
            'status':False,
            'message':'Failed to add new role!'
        }
        Systemp_log(str(e), "add_new_role").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

# UPDATE
@roles.put('')
@swag_from('../docs/roles/update.yaml')
@token_required_and_permissions
def update_role(role, permissions):
    try:
        # Create connection
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Check xem có phải Developer không?
        if role < DEVELOPER:
            ret = {
                'status':False,
                'message':'Sorry, permission denied!'
            }
            return jsonify(ret), HTTP_403_FORBIDDEN

        # Check xem có permission không?
        id_permission = MANAGE_PERMISSIONS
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

        role = request.json['role']
        new_role_name = request.json['new-name']

        print("Update [KnifeCNCSystem].[dbo].[Permission_Users] set RoleName = '"+new_role_name+"' where Role ='"+str(role)+"'")
        cursor.execute("Update [KnifeCNCSystem].[dbo].[Permission_Users] set RoleName = '"+new_role_name+"' where Role ='"+str(role)+"'")
        
        conn.commit()

        ret = {
            'status':True,
            'message':'Update role successfully!',
            'data':[]
        }

        # Show all permissions after update
        cursor.execute("select * from [KnifeCNCSystem].[dbo].[Permission_Users]")
        role_name_updated = cursor.fetchall()

        for item in role_name_updated:
            id, role_name, group, permissions = item
            ret['data'].append({
                'role': id,
                'role-name': role_name if role_name is None else role_name.strip(),
                'permissions': permissions,
            })

        ret['data'].sort(key=lambda item:item['role'], reverse=False)

        return jsonify(ret), HTTP_200_OK
    except Exception as e:
        ret = {
            'status':False,
            'message': str(e)
        }
        Systemp_log(str(e), "update_role").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()
    
# DELETE
@roles.delete('')
@swag_from('../docs/roles/delete.yaml')
@token_required_and_permissions
def delete_role(role, permissions):
    try:
        # Create connection
        conn = get_db_connection()
        cursor = conn.cursor()

        # Check xem có phải Developer không?
        if role < DEVELOPER:
            ret = {
                'status':False,
                'message':'Sorry, permission denied!'
            }
            return jsonify(ret), HTTP_403_FORBIDDEN

        # Check xem có permission không?
        id_permission = MANAGE_PERMISSIONS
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
        
        role_id = request.json['role']

        # check if arbor_code is not exist
        cursor.execute("select * from [KnifeCNCSystem].[dbo].[Permission_Users] where Role = '" + str(role_id) + "'")
        count_record_dups = cursor.fetchall()
        if count_record_dups == None or len(count_record_dups) == 0:
            return jsonify({
                        'status':False,
                        'message':'This role does not exist!'
                    })  , HTTP_400_BAD_REQUEST
        
        print("delete from [KnifeCNCSystem].[dbo].[Permission_Users] where Role = '" + str(role_id) + "'")
        cursor.execute("delete from [KnifeCNCSystem].[dbo].[Permission_Users] where Role = '" + str(role_id) + "'")
        
        conn.commit()

        # if insert data to Vending table successfully
        ret = {
            'status':True,
            'message':'Deleted role successfully!',
            'data': []
        }

        # show all roles after delete
        cursor.execute("select * from [KnifeCNCSystem].[dbo].[Permission_Users]")
        role_name_updated = cursor.fetchall()

        for item in role_name_updated:
            id, role_name, group, permissions = item
            ret['data'].append({
                'role': id,
                'group': group,
                'role-name': role_name if role_name is None else role_name.strip(),
                'permissions': permissions,
            })

        return jsonify(ret), HTTP_200_OK
    except Exception as e:
        ret = {
            'status':False,
            'message': str(e)
        }
        Systemp_log(str(e), "delete_role").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()