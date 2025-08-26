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

# CREATE
@permissions.post('')
@swag_from('../docs/permissions/add.yaml')
# @token_required_and_permissions
def add_new_permission():#role, permissions):
    try:
        # Create connection
        conn = get_db_connection()
        cursor = conn.cursor()

        permission_name = request.json['name']
        parent_permission_id = request.json['parent']

        # Check if parent_permission_id is not exist
        cursor.execute("select * from [BKM].[dbo].[Permissions_Levels] where id = '"+parent_permission_id+"' and is_deleted = 0")
        check_parent_permission_id = cursor.fetchone()

        if check_parent_permission_id is None or len(check_parent_permission_id) == 0:
            ret = {
                'status': False,
                'message': 'Parent permission id is not exist!'
            }
            return jsonify(ret), HTTP_400_BAD_REQUEST

        # Get level of parent permission
        parent_permission_level = check_parent_permission_id[2]

        # Check if permission name is duplicated
        cursor.execute("select * from [BKM].[dbo].[Permissions_Levels] where permission_name = '" + permission_name + "' and is_deleted = 0")
        check_duplicated_permission = cursor.fetchone()

        if check_duplicated_permission is not None and len(check_duplicated_permission) > 0:
            ret = {
                'status': False,
                'message': 'This permission has already existed!'
            }
            return jsonify(ret), HTTP_400_BAD_REQUEST

        # Get biggest id in Permissions_Levels table
        cursor.execute("select top(1) id from [BKM].[dbo].[Permissions_Levels] order by id desc")
        biggest_id = cursor.fetchone()

        if biggest_id is None or len(biggest_id) == 0:
            biggest_id = 0
        biggest_id = biggest_id[0]

        # Add new permission to Permissions_Levels table
        print("insert into [BKM].[dbo].[Permissions_Levels] values ('"+ str(biggest_id + 1) +"', '"+ permission_name +"', '"+ str(parent_permission_level + 1) +"', 0)")
        cursor.execute("insert into [BKM].[dbo].[Permissions_Levels] values ('"+ str(biggest_id + 1) +"', '"+ permission_name +"', '"+ str(parent_permission_level + 1) +"', 0)")

        # Insert relationship between of parent permission with new permission
        cursor.execute("insert into [BKM].[dbo].[Permission_Id_Details] values ('"+ str(parent_permission_id) +"', '"+ str(biggest_id + 1) +"', 0)")

        # Commit
        cursor.commit()

        ret = {
            'status':True,
            'message':'Add new permission successfully!',
            'data': []
        }

        # Show all permissions after add new permission
        cursor.execute("select * from [BKM].[dbo].[Permissions_Levels] where is_deleted = 0")
        permissions_updated = cursor.fetchall()

        for item in permissions_updated:
            ret['data'].append({
                'id':item[0],
                'permission_name': item[1],
                'permission_level': item[2]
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

# UPDATE PERMISSIONS NAME
@permissions.put('')
@swag_from('../docs/permissions/update.yaml')
# @token_required_and_permissions
def update_permission_name():#role, permissions):
    try:
        # Create connection
        conn = get_db_connection()
        cursor = conn.cursor()

        id = request.json['id']
        new_permission_name = request.json['new_name']

        # Check where id is exist
        print("select * from [BKM].[dbo].[Permissions_Levels] where id = "+str(id)+"")
        cursor.execute("select * from [BKM].[dbo].[Permissions_Levels] where id = "+str(id)+"")
        check_id_exist = cursor.fetchone()

        if check_id_exist is None or len(check_id_exist) == 0:
            ret = {
                'status': False,
                'message': 'Permission id is not exist!'
            }
            return jsonify(ret), HTTP_400_BAD_REQUEST

        # Check whether new_permission_name is duplicated
        cursor.execute("select * from [BKM].[dbo].[Permissions_Levels] where permission_name = '" + new_permission_name + "' and is_deleted = 0")
        check_duplicated_permission = cursor.fetchone()

        if check_duplicated_permission is not None and len(check_duplicated_permission) > 0:
            ret = {
                'status': False,
                'message': 'This permission has already existed!'
            }
            return jsonify(ret), HTTP_400_BAD_REQUEST

        # Update permission name
        print("Update [BKM].[dbo].[Permissions_Levels] set permission_name = '"+ new_permission_name +"' where id ='"+ str(id) +"'")
        cursor.execute("Update [BKM].[dbo].[Permissions_Levels] set permission_name = '"+new_permission_name+"' where Id ='"+ str(id) +"'")

        conn.commit()

        ret = {
            'status':True,
            'message':'Update permission name successfully!',
            'data':[]
        }

        # Show all permissions after update
        cursor.execute("WITH DeletedPermissions AS (SELECT id FROM Permissions_Levels WHERE is_deleted = 1 UNION ALL SELECT B.next_permission_id FROM Permission_Id_Details B INNER JOIN DeletedPermissions DP ON B.id = DP.id WHERE B.is_deleted = 0) SELECT A.* FROM Permissions_Levels A LEFT JOIN DeletedPermissions DP ON A.id = DP.id WHERE A.is_deleted = 0 AND DP.id IS NULL;")
        permission_name_updated = cursor.fetchall()

        for item in permission_name_updated:
            ret['data'].append({
                'id': item[0],
                'permission_name': item[1],
                'permission_level': item[2]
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
@permissions.delete('/<string:permission_id>')
@swag_from('../docs/permissions/delete.yaml')
# @token_required_and_permissions
def delete_permission(permission_id):#role, permissions):
    try:
        # Create connection
        conn = get_db_connection()
        cursor = conn.cursor()

        # Check whether permission is existed or not
        cursor.execute("select * from [BKM].[dbo].[Permissions_Levels] where id = '" + str(permission_id) + "'")
        check_id_existed = cursor.fetchone()
        if check_id_existed == None or len(check_id_existed) == 0:
            ret = {
                'status': False,
                'message': 'Permission id is not exist!'
            }
            return jsonify(ret), HTTP_400_BAD_REQUEST

        # Can not delete Base permission
        permission_level = check_id_existed[2]
        if permission_level == 0:
            ret = {
                'status': False,
                'message': 'Can not delete Base permission!'
            }
            return jsonify(ret), HTTP_400_BAD_REQUEST

        # Get all permission children of permission_id
        cursor.execute("WITH RecursiveChildren AS (SELECT id, next_permission_id FROM Permission_Id_Details WHERE id = "+str(permission_id)+" UNION ALL SELECT B.id, B.next_permission_id FROM Permission_Id_Details B INNER JOIN RecursiveChildren RC ON B.id = RC.next_permission_id WHERE B.is_deleted = 0) SELECT A.* FROM Permissions_Levels A INNER JOIN RecursiveChildren RC ON A.id = RC.next_permission_id WHERE A.is_deleted = 0;")
        all_permission_children = cursor.fetchall()

        # Set is_deleted of Permissions_Levels is 1
        cursor.execute("update [BKM].[dbo].[Permissions_Levels] set is_deleted = 1 where id = '"+str(permission_id)+"'")
        for permission_child in all_permission_children:
            cursor.execute("update [BKM].[dbo].[Permissions_Levels] set is_deleted = 1 where id = '"+str(permission_child[0])+"'")
        cursor.commit()

        # Delete this permission and all permission children of it in Roles_Permissions
        cursor.execute("update [BKM].[dbo].[Roles_Permissions] set is_deleted = 1 where permission_id = "+str(permission_id)+"")
        for permission_child in all_permission_children:
            cursor.execute("update [BKM].[dbo].[Roles_Permissions] set is_deleted = 1 where permission_id = '"+str(permission_child[0])+"'")
        cursor.commit()

        # Get parent permission id of deleted permission
        cursor.execute("select top(1) * from Permission_Id_Details where next_permission_id = "+str(permission_id)+"")
        parent_permission_id = cursor.fetchone()[0]

        # Update permission_hex of parent permission
        cursor.execute("select role, permission_hex from Roles_Permissions where permission_id = '"+str(parent_permission_id)+"'")
        all_parent_permission_hexs = cursor.fetchall()

        # Sửa chỗ này nữa là được, update
        for parent_permission_hex in all_parent_permission_hexs:
            # Check xem có permission không?
            binary_number = bin(int(parent_permission_hex[1], 16))[2:]

            cursor.execute("select ROW_NUMBER() OVER (ORDER BY a.id) as stt, a.permission_name as root_permission, b.next_permission_id, c.permission_name as next_permission_name, c.is_deleted from Permissions_Levels a left join Permission_Id_Details b on a.id = b.id left join Permissions_Levels c on b.next_permission_id = c.id where a.permission_level = '"+ str(permission_level - 1) +"' and a.id = '"+ str(parent_permission_id) +"'")
            num_permissions = cursor.fetchall()

            # Lấy số lượng bit của parent_permission_hex trước khi xóa
            binary_number = binary_number.zfill(len(num_permissions))

            print('before:', binary_number)

            # Lấy chuỗi binary của parent permission sau khi xóa permission hiện tại
            parent_permission_binary = ''
            for item in num_permissions:
                print((item[0], item[1], item[2], item[3], item[4]))
                if item[4] != 1:
                    parent_permission_binary = binary_number[-int(item[0])] + parent_permission_binary

            print('after:', parent_permission_binary)

            parent_permission_hex_updated = hex(int(parent_permission_binary, 2))[2:]

            cursor.execute("update [BKM].[dbo].[Roles_Permissions] set permission_hex = '"+ parent_permission_hex_updated +"' where role = '"+ parent_permission_hex[0] +"' and permission_id = '"+ str(parent_permission_id) +"'")
            cursor.commit()
        # If delete permission successfully
        ret = {
            'status':True,
            'message':'Deleted permission successfully!',
            'data': []
        }

        # Get all permissions after delete (all permission is child of deleted permission will not show)
        cursor.execute("WITH DeletedPermissions AS (SELECT id FROM Permissions_Levels WHERE is_deleted = 1 UNION ALL SELECT B.next_permission_id FROM Permission_Id_Details B INNER JOIN DeletedPermissions DP ON B.id = DP.id WHERE B.is_deleted = 0) SELECT A.* FROM Permissions_Levels A LEFT JOIN DeletedPermissions DP ON A.id = DP.id WHERE A.is_deleted = 0 AND DP.id IS NULL;")
        permission_name_deleted = cursor.fetchall()

        for item in permission_name_deleted:
            ret['data'].append({
                'id': item[0],
                'permission_name': item[1],
                'permission_level': item[2]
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

# ASSIGN ROLE ACCESS TO PERMISSION - (Can access -> can not access) and (Can not access -> can access) (Lúc tạo permission thì toàn bộ các
#  role mặc định chưa có quyền truy cập vào -> chuột phải vào chọn những Role có thể access vào permission này -> sau đó )

# API này yêu cầu phải biết toàn bộ những Role có thể bật khả năng access cho permission hiện tại

# Ban đầu, phải show list = list1 = list các role có thể access permission này + list2 = list các role đã được access permission này rồi
# Khi user chuột phải vào 1 permission thì list hiện lên, user có thể bật tắt access và can not access cho các role, gửi cho api
# input:  list_1 = list các role có thể access permission này sau chỉnh sửa + list2 = list_2 các role đã được access permission này rồi

# -> kiểm tra các permission khác biệt giữa list_1 >< list1, list_2 >< list2 -> đổi permission_hex cha và con của permission hiện tại.