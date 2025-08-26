from constants.http_status_code import *
from flask import Blueprint, app, request, jsonify
from werkzeug.security import check_password_hash, generate_password_hash
from flask_jwt_extended import jwt_required, create_access_token, create_refresh_token, get_jwt_identity
from flasgger import swag_from
from database import *
from error_handle import *
import random
import traceback
from utils.database import *
from controller.auth_middleware import *
from constants.permission_code import *

arbors = Blueprint("arbors", __name__, url_prefix="/api/v1/arbors")

# CREATE
@arbors.post('')
@swag_from('../docs/arbors/add_new_arbor_record.yaml')
@token_required_and_permissions
def add_new_arbor_record(role, permissions):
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
        id_permission = ARBOR_MANAGER_ADD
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
        arbor_code = request.json['arbor-code']
        arbor_type = request.json['arbor-type']

        # Check if arbor_code is duplicated
        cursor.execute("select * from [KnifeCNCSystem].[dbo].[Arbor] where ArborCode = '" + arbor_code + "'")
        count_record_dups = cursor.fetchall()

        if len(count_record_dups) > 0:
            ret = {
                'status':False,
                'message':'This arbor code already exists!'
            }
            return jsonify(), HTTP_400_BAD_REQUEST
        
        print("insert into [KnifeCNCSystem].[dbo].[Arbor](ArborCode, ArborType, Status) values ('" + arbor_code + "', '" + arbor_type + "', 'free')")
        cursor.execute("insert into [KnifeCNCSystem].[dbo].[Arbor](ArborCode, ArborType, Status) values ('" + arbor_code + "', '" + arbor_type + "', 'free')")
        conn.commit()

        # If insert data to arbor table successfully
        ret = {
            'status':True,
            'message':'Save data successfully!'
        }

        return jsonify(ret), HTTP_201_CREATED
    except Exception as e:
        ret = {
            'status':False,
            'message':'Save Data Fail'
        }
        Systemp_log(traceback.format_exc(), "add_new_arbor_record").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

def check_null(string_value):
    if string_value == None:
        return 'NULL'
    return "'"+str(string_value)+"'"
    
# UPDATE
@arbors.put('/<string:arbor_code>')
@swag_from('../docs/arbors/update_one_arbor_record.yaml')
@token_required_and_permissions
def update_one_arbor_record(role, permissions, arbor_code):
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
        id_permission = ARBOR_MANAGER_UPDATE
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
        arbor_type = request.json['arbor-type']
        tool_type = request.json['tool-type']
        quantity_of_toolheads = request.json['quantity-of-toolheads']
        toollife_limit = request.json['toollife-limit']
        life = request.json['life']
        machine = request.json['machine']
        tool_holder = request.json['tool-holder']
        length = request.json['length']
        l_repair = request.json['l-repair']
        d_repair = request.json['d-repair']
        status = request.json['status']
        work_order = request.json['work-order']
        product_name = request.json['product-name']

        # Check if arbor_code is not exist
        cursor.execute("select * from [KnifeCNCSystem].[dbo].[Arbor] where ArborCode = '" + arbor_code + "'")
        count_record_dups = cursor.fetchall()

        if is_query_result_empty(count_record_dups):
            ret = {
                    'status':False,
                    'message':'This arbor code does not exist!'
                }
            return jsonify(ret), HTTP_400_BAD_REQUEST
        
        cursor.execute("update [KnifeCNCSystem].[dbo].[Arbor] set ArborType = " + check_null(arbor_type) + ", ToolType = " + check_null(tool_type) + ", Quantity_Of_ToolHeads = " + check_null(quantity_of_toolheads) + ", Toollife_limit = " + check_null(toollife_limit) + ", Life = " + check_null(life) + ", Machine = " + check_null(machine) + ", ToolHolder = " + check_null(tool_holder) + ", Length = " + check_null(length) + ", L_Repair = " + check_null(l_repair) + ", D_Repair = " + check_null(d_repair) + ", Status = " + check_null(status) + ", Workorder = " + check_null(work_order) + ", Productname = " + check_null(product_name) + " where ArborCode = '" + arbor_code + "'")
        conn.commit()

        # If update arbor record successfully
        ret = {
            'status':True,
            'message':'Update data successfully!'
        }

        return jsonify(ret), HTTP_201_CREATED
    except Exception as e:
        ret = {
            'status':False,
            'message': str(e)
        }
        Systemp_log(str(e), "update_one_arbor_record").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

# GET
@arbors.get("")
@swag_from("../docs/arbors/get_all_datas.yaml")
@token_required_and_permissions
def get_all_datas(role, permissions):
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
        id_permission = ARBOR_MANAGER_VIEW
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

        cursor.execute("select * FROM [KnifeCNCSystem].[dbo].[Arbor]")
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
                'message':'Get all arbors successfully!',
                'data':[]
            }
        
        for item in all_records:
            idx, arbor_code, arbor_type, tool_type, quantity_of_toolheads, toollife_limit, life, machine, tool_holder, lenght, l_repair, d_repair, status, work_order, product_name = item
            ret['data'].append({
                'arbor-code':arbor_code.strip(),
                'arbor-type':arbor_type.strip(),
                'tool-type':tool_type,
                'quantity-of-toolheads': quantity_of_toolheads,
                'toollife-limit':toollife_limit,
                'life':life,
                'machine':machine,
                'tool-holder':tool_holder,
                'length':lenght,
                'l-repair':l_repair,
                'd-repair':d_repair,
                'status':status,
                'work-order':work_order,
                'product-name':product_name,
            })

        return jsonify(ret), HTTP_200_OK
    except Exception as e:
        ret = {
            'status':False,
            'message': str(e)
        }
        Systemp_log(traceback.format_exc(), "get_all_arbors").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

# DELETE  
@arbors.delete('/<string:arbor_code>')
@swag_from('../docs/arbors/delete_one_arbor_record.yaml')
@token_required_and_permissions
def delete_one_arbor_record(role, permissions, arbor_code):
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
        id_permission = ARBOR_MANAGER_DELETE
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

        # Check if arbor_code is not exist
        cursor.execute("select * from [KnifeCNCSystem].[dbo].[Arbor] where ArborCode = '" + arbor_code + "'")
        count_record_dups = cursor.fetchall()

        if is_query_result_empty(count_record_dups):
            ret = {
                    'status':False,
                    'message':'This arbor code does not exist!'
                }
            return jsonify(ret), HTTP_400_BAD_REQUEST
        
        print("delete from [KnifeCNCSystem].[dbo].[Arbor] where ArborCode = '" + arbor_code + "'")
        cursor.execute("delete from [KnifeCNCSystem].[dbo].[Arbor] where ArborCode = '" + arbor_code + "'")
        conn.commit()

        # If delete arbor record from arbor table successfully
        ret = {
            'status':True,
            'message':'Delete data successfully!'
        }

        return jsonify(ret), HTTP_201_CREATED
    except Exception as e:
        ret = {
            'status':False,
            'message': str(e)
        }
        Systemp_log(str(e), "delete_one_arbor_record").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

# GET
@arbors.get("/<string:machine>/<int:tool_holder>")
@swag_from("../docs/arbors/get_one_record.yaml")
def get_one_record(machine, tool_holder):
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute("select * from [KnifeCNCSystem].[dbo].[Arbor] where Machine = '" + machine +"' and ToolHolder = '" + str(tool_holder) + "'")
        arbor_record = cursor.fetchone()

        # If data from query is empty
        if is_query_result_empty(arbor_record):
            ret = {
                'status':False,
                'message':'Not exist machine!'
            }
            return jsonify(ret),HTTP_400_BAD_REQUEST
        
        # Elif data from query is not empty
        ret = {
                'status':True,
                'message':'Get arbor record successfully!',
            }
        
        list_cols = ['arbor-code', 'arbor-type', 'tool-type', 'quantity-of-toolheads', 'tool-life-limit', 'life', 'machine', 'tool-holder', 'length', 'l-repair', 'd-repair', 'status', 'work-order', 'product-name']
        data_dict = {}

        for idx in range(14):
            data_dict[list_cols[idx]] = str(arbor_record[idx+1]).strip()
        
        ret['data']  = data_dict
        return jsonify(ret), HTTP_200_OK    
    except Exception as e:
        ret = {
            'status':False,
            'message': str(e)
        }
        Systemp_log(traceback.format_exc(), "get_one_record").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()
    
@arbors.get("/workshop_infor/<string:workshop>")
@swag_from("../docs/arbors/get_workshop_infor.yaml")
@token_required_and_permissions
def get_workshop_infor(workshop, role, permissions):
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

        cursor.execute("select a.MC_Name, a.DMC_Product, a.OP, 0 AS Wait, CASE WHEN a.MC_Name not in (SELECT Machine from [KnifeCNCSystem].[dbo].[Arbor]) THEN 0 ELSE (SELECT COUNT(*) FROM [KnifeCNCSystem].[dbo].[Arbor] b WHERE b.Status = 'installed' and b.Quantity_Of_ToolHeads != 0 and b.Machine = a.MC_Name and ((b.Toollife_limit <= 300 and b.Toollife_limit - b.Life <= 6) or (b.Toollife_limit > 300 and b.Toollife_limit - b.Life <= 10))) END AS Limited from [KnifeCNCSystem].[dbo].[Machine] a where a.Area = '"+ workshop +"' order by a.MC_Name")
        machine_records = cursor.fetchall()

        # If data from query is empty
        if is_query_result_empty(machine_records):
            ret = {
                'status':False,
                'message':'Not exist machine!'
            }
            return jsonify(ret), HTTP_400_BAD_REQUEST
        
        # Elif data from query is not empty
        ret = {
                'status':True,
                'message':'Get workshop information successfully!',
                'data':[]
            }
        
        random_list = ["Offline", "CNC Auto", "Offline -16", "MDI", "Handle", "JOG", "EDIT"]
        for item in machine_records:
            machine_name, dmc_product, op, wait, limited = item
            if 'MC22' not in machine_name:
                ret['data'].append({
                    'machine-name':machine_name,
                    'dmc-product': dmc_product,
                    'op': op,
                    'high':wait,
                    'critical':limited,
                    'status': random.choice(random_list)
                })

        return jsonify(ret), HTTP_200_OK
    except Exception as e:
        ret = {
            'status':False,
            'message': str(e)
        }
        Systemp_log(traceback.format_exc(), "get_workshop_infor").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

# WAIT
@arbors.get("/wait")
@swag_from("../docs/arbors/get_arbor_wait_data.yaml")
@token_required_and_permissions
def get_arbor_wait_data(role, permissions):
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
        id_permission = HIGH_ARBORS_VIEW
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

        cursor.execute("select * from [KnifeCNCSystem].[dbo].[Arbor] where Life is not null and Quantity_Of_ToolHeads != 0 and Status = 'installed' and (1 - CAST(Life AS DECIMAL)/(Toollife_limit*Quantity_Of_ToolHeads))*100 > 5 and (1 - CAST(Life AS DECIMAL)/(Toollife_limit*Quantity_Of_ToolHeads))*100 <= 10 order by Id")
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
                'message':'Get all wait arbors successfully!',
                'data':[]
            }
        
        for item in all_records:
            idx, arbor_code, arbor_type, tool_type, quantity_of_toolheads, toollife_limit, life, machine, tool_holder, lenght, l_repair, d_repair, status, work_order, product_name = item
            ret['data'].append({
                'arbor-code':arbor_code.strip(),
                'arbor-type':arbor_type.strip(),
                'tool-type':tool_type,
                'quantity-of-toolheads': quantity_of_toolheads,
                'toollife-limit':toollife_limit,
                'life':life,
                'machine':machine,
                'tool-holder':tool_holder,
                'length':lenght,
                'l-repair':l_repair,
                'd-repair':d_repair,
                'status':status,
                'work-order':work_order,
                'product-name':product_name
            })
        return jsonify(ret), HTTP_200_OK
    
    except Exception as e:
        ret = {
            'status':False,
            'message': str(e)
        }
        Systemp_log(traceback.format_exc(), "get_arbor_wait_data").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()
    
# LIMITED
@arbors.get("/limited")
@swag_from("../docs/arbors/get_arbor_limited_data.yaml")
@token_required_and_permissions
def get_arbor_limited_data(role, permissions):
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
        id_permission = CRITICAL_ARBORS_VIEW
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
        
        cursor.execute("select * from [KnifeCNCSystem].[dbo].[Arbor] where Life is not null and Quantity_Of_ToolHeads != 0 and Status = 'installed' and (1 - CAST(Life AS DECIMAL)/(Toollife_limit*Quantity_Of_ToolHeads))*100 <= 5 order by Id")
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
                'message':'Get all limited arbors successfully!',
                'data':[]
            }
        
        for item in all_records:
            idx, arbor_code, arbor_type, tool_type, quantity_of_toolheads, toollife_limit, life, machine, tool_holder, lenght, l_repair, d_repair, status, work_order, product_name = item
            ret['data'].append({
                'arbor-code':arbor_code.strip(),
                'arbor-type':arbor_type.strip(),
                'tool-type':tool_type,
                'quantity-of-toolheads': quantity_of_toolheads,
                'toollife-limit':toollife_limit,
                'life':life,
                'machine':machine,
                'tool-holder':tool_holder,
                'length':lenght,
                'l-repair':l_repair,
                'd-repair':d_repair,
                'status':status,
                'work-order':work_order,
                'product-name':product_name
            })
        return jsonify(ret), HTTP_200_OK
    
    except Exception as e:
        ret = {
            'status':False,
            'message': str(e)
        }
        Systemp_log(traceback.format_exc(), "get_arbor_limited_data").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()
    
# ASSIGNED
@arbors.get("/assigned")
@swag_from("../docs/arbors/get_arbor_assigned_data.yaml")
@token_required_and_permissions
def get_arbor_assigned_data(role, permissions):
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
        id_permission = ASSIGNED_ARBORS_VIEW
        binary_number = bin(int(permissions, 16))[2:]

        cursor.execute("select count(*) from [KnifeCNCSystem].[dbo].[Permission_Name]")
        num_permissions = cursor.fetchone()

        binary_number = binary_number.zfill(num_permissions[0])
        print(binary_number)
        print(id_permission)
        print(binary_number[-id_permission])
        permission_value = binary_number[-id_permission]

        if not int(permission_value):
            ret = {
                'status':False,
                'message':'Sorry, your role does not have this permission!'
            }
            return jsonify(ret), HTTP_403_FORBIDDEN
        
        cursor.execute("select * from [KnifeCNCSystem].[dbo].[Arbor] where Status = 'assigned' and Quantity_Of_ToolHeads != 0 order by Id")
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
                'message':'Get all assigned arbor successfully!',
                'data':[]
            }
        
        for item in all_records:
            idx, arbor_code, arbor_type, tool_type, quantity_of_toolheads, toollife_limit, life, machine, tool_holder, lenght, l_repair, d_repair, status, work_order, product_name = item
            ret['data'].append({
                'arbor-code':arbor_code.strip(),
                'arbor-type':arbor_type.strip(),
                'tool-type':tool_type,
                'quantity-of-toolheads': quantity_of_toolheads,
                'toollife-limit':toollife_limit,
                'life':life,
                'machine':machine,
                'tool-holder':tool_holder,
                'length':lenght,
                'l-repair':l_repair,
                'd-repair':d_repair,
                'status':status,
                'work-order':work_order,
                'product-name':product_name
            })

        return jsonify(ret), HTTP_200_OK
    except Exception as e:
        ret = {
            'status':False,
            'message': str(e)
        }
        Systemp_log(traceback.format_exc(), "get_arbor_assigned_data").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()
    
@arbors.get("/workorder_infor/<string:work_order_code>")
@swag_from("../docs/arbors/get_workorder_infor.yaml")
def get_workorder_infor(work_order_code):
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute("select distinct(Machine) from Arbor where Workorder = '"+ work_order_code +"'")
        workorder_infors = cursor.fetchall()

        # If data from query is empty
        if is_query_result_empty(workorder_infors):
            ret = {
                'status':False,
                'message':'Not exist machine!'
            }
            return jsonify(ret), HTTP_400_BAD_REQUEST
        
        # Elif data from query is not empty
        ret = {
                'status':True,
                'message':'Get work order information successfully!',
                'data':[]
            }
        
        for item in workorder_infors:
            machine = item[0]
            ret['data'].append(machine)
        
        return jsonify(ret), HTTP_200_OK
    except Exception as e:
        ret = {
            'status':False,
            'message': str(e)
        }
        Systemp_log(str(e), "get_workorder_infor").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()
    
@arbors.get("/alarm_history/<string:time_start>/<string:time_end>")
@swag_from("../docs/arbors/get_alarm_history.yaml")
@token_required_and_permissions
def alarmhis(role, permissions, time_start, time_end):
    try:
        # Create connection
        conn = get_db_connection()
        cursor = conn.cursor()

        conn_temp = pyodbc.connect('Driver={SQL Server}; Server=192.168.8.21; uid=sa; pwd=1234;Database=GC; Trusted_Connection=No;',timeout=1)
        cursor_temp = conn_temp.cursor()

        # Check xem có phải Manager không?
        if role < 1:
            ret = {
                'status':False,
                'message':'Sorry, permission denied!'
            }
            return jsonify(ret), HTTP_403_FORBIDDEN
        
        # Check xem có permission không?
        id_permission = ALARM_HISTORY_VIEW
        binary_number = bin(int(permissions, 16))[2:]
        print('binary_number ', binary_number)

        cursor.execute("select count(*) from [KnifeCNCSystem].[dbo].[Permission_Name]")
        num_permissions = cursor_temp.fetchone()

        binary_number = binary_number.zfill(num_permissions[0])
        permission_value = binary_number[-id_permission]

        if not int(permission_value):
            ret = {
                'status':False,
                'message':'Sorry, your role does not have this permission!'
            }
            return jsonify(ret), HTTP_403_FORBIDDEN
        
        # Lấy số lượng con hàng của công đơn được quét
        cursor_temp.execute("select * FROM [GC].[dbo].[AlarmHis] where Alarm_End>= '"+ time_start +"' and Alarm_End <= '"+ time_end +"'")
        alarmhis = cursor_temp.fetchall()
        
        # If data from query is empty
        if is_query_result_empty(alarmhis):
            ret = {
                'status':False,
                'message':'Not exist data!'
            }
            return jsonify(ret), HTTP_400_BAD_REQUEST
        
        # Nếu có dữ liệu thì tiếp tục xử lý
        ret = {
                'status':True,
                'message':'Get alarm history successfully!',
                'data':[]
            }

        for item in alarmhis:
            id, machine_name, alarm_start, alarm_end, alarm_type, alarm_no, alarm_msg, no = item
            ret['data'].append({
                'id': id,
                'machine-name': machine_name,
                'alarm-start': alarm_start.strftime('%Y-%m-%d %H:%M:%S') if alarm_start is not None else alarm_start,
                'alarm-end': alarm_end.strftime('%Y-%m-%d %H:%M:%S') if alarm_end is not None else alarm_end,
                'alarm-type': alarm_type,
                'alarm-no': alarm_no,
                'alarm-msg': alarm_msg,
                'no':no
            })
        
        return jsonify(ret), HTTP_200_OK
    except Exception as e:
        ret = {
            'status':False,
            'message': str(e)
        }
        Systemp_log(traceback.format_exc(), "alarm_history").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()
        if cursor_temp:
            cursor_temp.close()
        if conn_temp:
            conn_temp.close()