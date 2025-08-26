from constants.http_status_code import *
from flask import Blueprint, app, request, jsonify
from werkzeug.security import check_password_hash, generate_password_hash
from flask_jwt_extended import jwt_required, create_access_token, create_refresh_token, get_jwt_identity
from flasgger import swag_from
from database import *
from error_handle import *
import traceback
import pandas as pd
import re
from utils.database import *
from utils.validators import *
from controller.auth_middleware import *
from constants.permission_code import *

boms = Blueprint("boms", __name__, url_prefix="/api/v1/boms")
    
# READ
@boms.get("")
@swag_from("../docs/boms/get_all_datas.yaml")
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
        id_permission = BOM_MANAGER_VIEW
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

        cursor.execute("select * FROM [KnifeCNCSystem].[dbo].[Bom]")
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
                'message':'Success',
                'data':[]
            }
        
        for item in all_records:
            idx, machine_name, dmc_product, op, tool_type, tool_type_R, tool_holder, arbor_type, quantity_of_toolheads, tool_useage, tool_usage_R, diameter, tolerance = item
            ret['data'].append({
                'idx': idx,
                'machine-name':machine_name.strip(),
                'dmc-product':dmc_product.strip(),
                'op':op.strip(),
                'tool-type':tool_type.strip(),
                'tool-type-R': tool_type_R,
                'tool-holder':tool_holder,
                'arbor-type':arbor_type.strip(),
                'quantity-of-toolheads': quantity_of_toolheads,
                'tool-usage':tool_useage,
                'tool-usage-R': tool_usage_R,
                'diameter':diameter,
                'tolerance':tolerance
            })

        return jsonify(ret), HTTP_200_OK
    except Exception as e:
        ret = {
            'status':False,
            'message': str(e)
        }
        Systemp_log(traceback.format_exc(), "get_all_datas").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

# UPDATE
@boms.put('/<int:id>')
@swag_from('../docs/boms/update_one_bom_record.yaml')
@token_required_and_permissions
def update_one_bom_record(id, role, permissions):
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
        id_permission = BOM_MANAGER_UPDATE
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
        
        machine_name = request.json['machine-name']
        dmc_product = request.json['dmc-product']
        op = request.json['op']
        tool_type = request.json['tool-type']
        tool_type_R = request.json['tool-type-R']
        tool_holder = request.json['tool-holder']
        arbor_type = request.json['arbor-type']
        quantity_of_toolheads = request.json['quantity-of-toolheads']
        tool_usage = request.json['tool-usage']
        tool_usage_R = request.json['tool-usage-R']
        diameter = request.json['diameter']
        tolerance = request.json['tolerance']

        # Check if input_id is not exist
        cursor.execute("select * from [KnifeCNCSystem].[dbo].[Bom] where Id = " + str(id) + "")
        count_record_dups = cursor.fetchall()

        if is_query_result_empty(count_record_dups):
            ret = {
                    'status':False,
                    'message':'This bom id does not exist!'
                }
            return jsonify(ret), HTTP_400_BAD_REQUEST
        
        print("update [KnifeCNCSystem].[dbo].[Bom] set Machine_name = " + check_null(machine_name) + ", DMC_Product = " + check_null(dmc_product) + ", OP = " + check_null(op) + ", ToolType = " + check_null(tool_type) + ", ToolType_R = "+ check_null(tool_type_R) +", ToolHolder = " + check_null(tool_holder) + ", ArborType = " + check_null(arbor_type) + ", Quantity_Of_ToolHeads = " + check_null(quantity_of_toolheads) + ", ToolUseage = " + check_null(tool_usage) + ", ToolUseage_R = "+ check_null(tool_usage_R) +", Diameter = " + check_null(diameter) + ", Tolerance = " + check_null(tolerance) + " where Id = " + str(id) + "")
        cursor.execute("update [KnifeCNCSystem].[dbo].[Bom] set Machine_name = " + check_null(machine_name) + ", DMC_Product = " + check_null(dmc_product) + ", OP = " + check_null(op) + ", ToolType = " + check_null(tool_type) + ", ToolType_R = "+ check_null(tool_type_R) +", ToolHolder = " + check_null(tool_holder) + ", ArborType = " + check_null(arbor_type) + ", Quantity_Of_ToolHeads = " + check_null(quantity_of_toolheads) + ", ToolUseage = " + check_null(tool_usage) + ", ToolUseage_R = "+ check_null(tool_usage_R) +", Diameter = " + check_null(diameter) + ", Tolerance = " + check_null(tolerance) + " where Id = " + str(id) + "")
        conn.commit()

        # If update bom data successfully
        ret = {
            'status':True,
            'message':'Update data successfully!'
        }

        return jsonify(ret), HTTP_200_OK
    except Exception as e:
        ret = {
            'status':False,
            'message': str(e)
        }
        Systemp_log(str(e), "update_one_bom_record").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

# DELETE 
@boms.delete('/<string:id>')
@swag_from('../docs/boms/delete_one_bom_record.yaml')
@token_required_and_permissions
def delete_one_bom_record(id, role, permissions):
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
        id_permission = BOM_MANAGER_DELETE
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
        
        # Check if id_input is not exist
        cursor.execute("select * from [KnifeCNCSystem].[dbo].[Bom] where Id = " + str(id) + "")
        count_record_dups = cursor.fetchall()

        if is_query_result_empty(count_record_dups):
            ret = {
                    'status':False,
                    'message':'This data does not exist'
                }
            return jsonify(ret), HTTP_400_BAD_REQUEST
        
        print("delete from [KnifeCNCSystem].[dbo].[Bom] where Id = " + str(id) + "")
        cursor.execute("delete from [KnifeCNCSystem].[dbo].[Bom] where Id = " + str(id) + "")
        conn.commit()

        # If delete bom data successfully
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
        Systemp_log(str(e), "delete_one_bom_record").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()
    
@boms.get("/cnc_infor/<string:machine_name>")
@swag_from("../docs/boms/cnc_infor.yaml")
def get_cnc_infor(machine_name):
    try:
        # Create connection
        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute("select * FROM [KnifeCNCSystem].[dbo].[Machine] where MC_Name = '"+ machine_name +"'")
        cnc_infor = cursor.fetchone()

        # If data from query is empty
        if is_query_result_empty(cnc_infor):
            ret = {
                'status':False,
                'message':'Not exist data!'
            }
            return jsonify(ret), HTTP_400_BAD_REQUEST
        
        # Elif data from query is not empty
        ret = {
                'status':True,
                'message':'Success',
                'data':[]
            }
        
        id, area, mc_name, dmc_product, op, proc_main, ip, count_default = cnc_infor
        ret['data'].append({
            'id':id,
            'area':area.strip(),
            'mc-name':mc_name.strip(),
            'dmc-product':dmc_product,
            'op':op.strip(),
            'proc-main':proc_main,
            'ip':ip,
            'count-default':count_default
        })

        return jsonify(ret), HTTP_200_OK
    except Exception as e:
        ret = {
            'status':False,
            'message': str(e)
        }
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()
    
@boms.post('/import_data') 
@swag_from('../docs/boms/import_data.yaml')
@token_required_and_permissions
def import_data_from_file(role, permissions):
    try:
        #  Create connection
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
        id_permission = BOM_MANAGER_IMPORT_DATA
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
        
        # Kiểm tra xem 'data' có nằm trong list files không
        if 'data' not in request.files:
            ret = {
                'status':False,
                'message':'No file part!'
            }
            return jsonify(ret), HTTP_400_BAD_REQUEST

        # Lấy file storage object
        uploaded_file = request.files['data']

        # Nếu all_records được truy vấn thành công
        ret = {
                'status':True,
                'message':'Success',
                "data": []
            }
        
        # Lấy file_name
        file_name = uploaded_file.filename

        # Lấy tên máy
        if len(file_name.split('OP')) == 2:
            machine_name = file_name.split('OP')[1].split('-')[1].split('.')[0]
        else:
            machine_name = file_name.split('OP')[2].split('-')[1].split('.')[0]
        
        # Xóa toàn bộ dữ liệu bảng Bom với Machine_Name là machine_name phía trên
        cursor.execute("delete from Bom where Machine_Name = '"+machine_name+"'")
        conn.commit()

        # Lấy danh sách các sheet
        xls_sheetnames = pd.ExcelFile(uploaded_file).sheet_names

        # Duyệt qua danh sách các sheetname rồi lấy dữ liệu của từng sheetname
        for sheetname in xls_sheetnames:
            sheet_data = pd.read_excel(uploaded_file, sheet_name=sheetname)
            
            # lấy op
            op = sheetname
            
            print(sheet_data.head())

            # lấy dmc_product
            dmc_product_text = sheet_data.at[2, "TIÊU CHUẨN DAO CỤ\nTHE STANDARD OF TOOL USEAGE"]
            dmc_product = dmc_product_text.split(":")[1].strip()[:8]

            # duyệt qua từng dòng của dataframe để lấy dữ liệu
            for idx, row in sheet_data.iterrows():
                if isinstance(row.iloc[0], int):
                    print(row)
                    print("row[0]", row.iloc[0])
                    
                    # Lấy tool_holder
                    tool_holder = row.iloc[1]

                    if tool_holder is None:
                        break
                    elif tool_holder == 'N/A':
                        tool_holder = '0'
                    elif isinstance(tool_holder, float):
                        break
                    else:
                        tool_holder = tool_holder.split('T')[1]
                        if '(' in tool_holder:
                            tool_holder = tool_holder.split('(')[0]

                    # Lấy tool_type và arbor_type
                    tool_type = row.iloc[3]
                    tool_type_R = None if isNaN(row.iloc[4]) else row.iloc[4]
                    print("row.iloc[8]", row.iloc[8])
                    arbor_type = row.iloc[8].replace("\n", "").replace("X", " ").replace("x", " ").replace("-", " ").strip()
    
                    all_arbor_types = []
                    if len(arbor_type.split('-')) > 0:
                        all_idxs = [m.start() for m in re.finditer('BT', arbor_type)] 
                        for idx in range(len(all_idxs)):
                            if idx != len(all_idxs) - 1:
                                all_arbor_types.append(arbor_type[all_idxs[idx]:all_idxs[idx+1]])
                            else:
                                all_arbor_types.append(arbor_type[all_idxs[idx]:])

                    arbor_type = ';'.join(all_arbor_types)

                    # Lấy quantity_of_toolheads
                    quantity_of_toolheads = row.iloc[13]

                    # Lấy tool_useage
                    tool_useage_to_check = row.iloc[14]
                    
                    if isinstance(tool_useage_to_check, int):
                        tool_useage = tool_useage_to_check
                    else:
                        if len(tool_useage_to_check.split(":")) > 1:
                            if len(tool_useage_to_check.split(":")) == 2:
                                if ')' in tool_useage_to_check.split(":")[1]:
                                    tool_useage = tool_useage_to_check.split(":")[1].replace(')', '')
                                else:
                                    tool_useage = tool_useage_to_check.split(":")[1]
                            elif len(tool_useage_to_check.split(":")) == 3:
                                if ":" in tool_useage_to_check.split()[2]:
                                    tool_useage = tool_useage_to_check.split()[2][1:]
                                else:
                                    tool_useage = tool_useage_to_check.split()[2]
                            else:
                                if 'PCS' in tool_useage_to_check.split(":")[1].split("\n")[0].strip():
                                    tool_useage = tool_useage_to_check.split(":")[1].split("\n")[0].strip().replace(' PCS', '')
                                else:
                                    tool_useage = tool_useage_to_check.split(":")[1].split("\n")[0].strip()
                        else:
                            tool_useage = 0

                    # Lấy tool_useage
                    tool_usage_R = 0 if isNaN(row.iloc[15]) else row.iloc[15]

                    # Lấy diameter và tolerance
                    diameter_tolerance = row.iloc[18]
                    diameter_tolerance = diameter_tolerance.split('+')

                    diameter = diameter_tolerance[0]
                    tolerance = diameter_tolerance[1]
                
                    print((machine_name, dmc_product, op, tool_type, tool_type_R, tool_holder, arbor_type, quantity_of_toolheads, tool_useage, tool_usage_R, diameter, tolerance))
                
                    cursor.execute( 
                            '''INSERT INTO Bom VALUES (?,?,?,?,?,?,?,?,?,?,?,?) ''',
                                machine_name,
                                dmc_product,
                                op,
                                tool_type,
                                tool_type_R, 
                                tool_holder,
                                arbor_type, 
                                quantity_of_toolheads,
                                tool_useage,
                                tool_usage_R,
                                diameter,
                                tolerance
                        )
                    cursor.commit()

        cursor.execute("select * FROM [KnifeCNCSystem].[dbo].[Bom]")
        all_records = cursor.fetchall()
        
        for item in all_records:
            idx, machine_name, dmc_product, op, tool_type, tool_type_R, tool_holder, arbor_type, quantity_of_toolheads, tool_useage, tool_usage_R, diameter, tolerance = item
            ret['data'].append({
                'idx': idx,
                'machine-name':machine_name.strip(),
                'dmc-product':dmc_product.strip(),
                'op':op.strip(),
                'tool-type':tool_type.strip(),
                'tool-type-R': tool_type_R,
                'tool-holder':tool_holder,
                'arbor-type':arbor_type.strip(),
                'quantity-of-toolheads': quantity_of_toolheads,
                'tool-usage':tool_useage,
                'tool-usage-R': tool_usage_R,
                'diameter':diameter,
                'tolerance':tolerance
            })
            
        ret = convert_to_json_serializable(ret)

        return jsonify(ret), HTTP_200_OK
    except Exception as e:
        ret = {
            'status':False,
            'message': str(e)
        }
        Systemp_log(traceback.format_exc(), "import_data_from_file").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()