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

permissions = Blueprint("permissions", __name__, url_prefix="/api/v1/permissions")

# GET
@permissions.get('')
@swag_from('../docs/permissions/permissions.yaml')
@token_required_and_permissions
def get_permissions(role, permissions):
    try:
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

        print("select * from [KnifeCNCSystem].[dbo].[Permission_Name]")
        cursor.execute("select * from [KnifeCNCSystem].[dbo].[Permission_Name]")
        all_records = cursor.fetchall()

        # If data from query is empty
        if is_query_result_empty(all_records):
            ret = {
                'status':False,
                'message':'Not exist any permission!'
            }
            return jsonify(ret), HTTP_400_BAD_REQUEST
        
        # Elif data from query is not empty
        ret = {
                'status':True,
                'message':'Get all permissions successfully!',
                'data':[]
            }
        
        for item in all_records:
            id, permission_name = item
            ret['data'].append({
                'id':id,
                'permission-name': permission_name
            })

        ret['data'].sort(key=lambda item:item['id'], reverse=False)

        return jsonify(ret), HTTP_200_OK
    except Exception as e:
        ret = {
            'status':False,
            'message': str(e)
        }
        Systemp_log(traceback.format_exc(), "get_permissions").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()
    
# CREATE
@permissions.post('')
@swag_from('../docs/permissions/add.yaml')
@token_required_and_permissions
def add_new_permission(role, permissions):
    try:
        # Create connection
        conn = get_db_connection()
        cursor = conn.cursor()

        # Check xem có phải Manager không?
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

        permission_name = request.json['permission-name']

        # Check if permission name is duplicated
        cursor.execute("select * from [KnifeCNCSystem].[dbo].[Permission_Name] where PermissionName = '" + permission_name + "'")
        count_record_dups = cursor.fetchall()

        if len(count_record_dups) > 0:
            return jsonify({
                        'status':False,
                        'message':'This permission already exists!'
                    })

        # Get biggest id in permission table
        cursor.execute("select top(1) id from [KnifeCNCSystem].[dbo].[Permission_Name] order by id desc")
        biggest_id = cursor.fetchone()

        if biggest_id is None or len(biggest_id) == 0:
            biggest_id = [0]
        biggest_id = biggest_id[0]

        print("insert into [KnifeCNCSystem].[dbo].[Permission_Name]"
            " values ('" + str(biggest_id + 1) + "', '" + permission_name + "')")
        cursor.execute("insert into [KnifeCNCSystem].[dbo].[Permission_Name]"
            " values ('" + str(biggest_id + 1) + "', '" + permission_name + "')")
        
        # commit
        conn.commit()

        # if add new permission is ok
        ret = {
            'status':True,
            'message':'Add new permission successfully!',
            'data': []
        }

        # show all permission after add a new
        cursor.execute("select * from [KnifeCNCSystem].[dbo].[Permission_Name]")
        permission_name_updated = cursor.fetchall()

        for item in permission_name_updated:
            id, permission_name = item
            ret['data'].append({
                'id':id,
                'permission-name': permission_name
            })

        ret['data'].sort(key=lambda item:item['id'], reverse=False)

        return jsonify(ret), HTTP_201_CREATED
    except Exception as e:
        ret = {
            'status':False,
            'message':'Failed to add new permission!'
        }
        Systemp_log(traceback.format_exc(), "add_new_permission").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

# Update permissions
@permissions.put('/value')
@swag_from('../docs/permissions/update_permissions.yaml')
@token_required_and_permissions
def update_permissions(role, permissions):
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
        
        data = request.json['data']

        for item in data:
            print("Update [KnifeCNCSystem].[dbo].[Permission_Users] set Permissions = '"+item["permissions"]+"' where Role ='"+str(item["role"])+"'")
            cursor.execute("Update [KnifeCNCSystem].[dbo].[Permission_Users] set Permissions = '"+item["permissions"]+"' where Role ='"+str(item["role"])+"'")
            conn.commit()

        ret = {
            'status':True,
            'message':'Update permissions successfully!',
            'data':[]
        }

        # show all permissions after update
        cursor.execute("select * from [KnifeCNCSystem].[dbo].[Permission_Users]")
        role_name_updated = cursor.fetchall()

        for item in role_name_updated:
            id, role_name, group, permissions = item
            print(type(permissions))
            ret['data'].append({
                'role': id,
                'role-name': role_name,
                'permissions': permissions if permissions is None else permissions.strip()
            })

        ret['data'].sort(key=lambda item:item['role'], reverse=False)

        return jsonify(ret), HTTP_200_OK
    except Exception as e:
        ret = {
            'status':False,
            'message': str(e)
        }
        Systemp_log(traceback.format_exc(), "update_permissions").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()
    
# UPDATE PERMISSIONS NAME
@permissions.put('/name')
@swag_from('../docs/permissions/update_name.yaml')
@token_required_and_permissions
def update_permission_name(role, permissions):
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

        id = request.json['id']
        new_permission_name = request.json['new-name']

        print("Update [KnifeCNCSystem].[dbo].[Permission_Name] set PermissionName = '"+new_permission_name+"' where Id ='"+str(id)+"'")
        cursor.execute("Update [KnifeCNCSystem].[dbo].[Permission_Name] set PermissionName = '"+new_permission_name+"' where Id ='"+str(id)+"'")
        
        conn.commit()

        ret = {
            'status':True,
            'message':'Update permission name successfully!',
            'data':[]
        }

        # show all permissions after update
        cursor.execute("select * from [KnifeCNCSystem].[dbo].[Permission_Name]")
        permission_name_updated = cursor.fetchall()

        for item in permission_name_updated:
            id, permission_name = item
            ret['data'].append({
                'id': id,
                'permission-name': permission_name if permission_name is None else permission_name.strip()
            })

        ret['data'].sort(key=lambda item:item['id'], reverse=False)

        return jsonify(ret), HTTP_200_OK
    except Exception as e:
        ret = {
            'status':False,
            'message': str(e)
        }
        Systemp_log(traceback.format_exc(), "update_permission_name").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

# DELETE
@permissions.delete('')
@swag_from('../docs/permissions/delete.yaml')
@token_required_and_permissions
def delete_permission(role, permissions):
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
        
        id = request.json['id']

        # check if arbor_code is not exist
        cursor.execute("select * from [KnifeCNCSystem].[dbo].[Permission_Name] where Id = '" + str(id) + "'")
        count_record_dups = cursor.fetchall()
        if count_record_dups == None or len(count_record_dups) == 0:
            return jsonify({
                        'status':False,
                        'message':'This permission does not exist!'
                    })  
        
        print("delete from [KnifeCNCSystem].[dbo].[Permission_Name] where Id = '" + str(id) + "'")
        cursor.execute("delete from [KnifeCNCSystem].[dbo].[Permission_Name] where Id = '" + str(id) + "'")
        
        conn.commit()

        # if insert data to Vending table successfully
        ret = {
            'status':True,
            'message':'Deleted permission successfully!',
            'data': []
        }

        # change ids of table which > id already delete
        print("select * from [KnifeCNCSystem].[dbo].[Permission_Name] where Id > "+str(id)+"")
        cursor.execute("select * from [KnifeCNCSystem].[dbo].[Permission_Name] where Id > "+str(id)+"")
        higher_ids = cursor.fetchall()

        for item in higher_ids:
            id_temp, permission_name = item

            cursor.execute("update [KnifeCNCSystem].[dbo].[Permission_Name] set Id = '"+ str(id_temp - 1) +"' where PermissionName = '"+ permission_name +"'")
            conn.commit()

        # show all permissions after delete
        cursor.execute("select * from [KnifeCNCSystem].[dbo].[Permission_Name]")
        permission_name_deleted = cursor.fetchall()

        for item in permission_name_deleted:
            id, permission_name = item
            ret['data'].append({
                'id': id,
                'permission-name': permission_name if permission_name is None else permission_name.strip()
            })
        
        ret['data'].sort(key=lambda item:item['id'], reverse=False)

        return jsonify(ret), HTTP_200_OK
    except Exception as e:
        ret = {
            'status':False,
            'message': str(e)
        }
        Systemp_log(traceback.format_exc(), "delete_permission").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()