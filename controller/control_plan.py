from constants.http_status_code import *
from flask import Blueprint, app, request, jsonify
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

control_plan = Blueprint("control_plan", __name__, url_prefix="/api/v1/bkm/control_plan")

def isNaN(num):
    return num != num

@control_plan.post('/import_data')
@swag_from('../docs/control_plan/import_control_plan_data.yaml')
# @token_required_and_permissions
def import_control_plan_data():#role, permissions):
    try:
        #  Create connection
        conn = get_db_connection()
        cursor = conn.cursor()

        # # Check xem có phải Manager không?
        # if role < 1:
        #     ret = {
        #         'status':False,
        #         'message':'Sorry, permission denied!'
        #     }
        #     return jsonify(ret), HTTP_403_FORBIDDEN

        # # Check xem có permission không?
        # id_permission = BOM_MANAGER_IMPORT_DATA
        # binary_number = bin(int(permissions, 16))[2:]

        # cursor.execute("select count(*) from [KnifeCNCSystem].[dbo].[Permission_Name]")
        # num_permissions = cursor.fetchone()

        # binary_number = binary_number.zfill(num_permissions[0])
        # permission_value = binary_number[-id_permission]

        # if not int(permission_value):
        #     ret = {
        #         'status':False,
        #         'message':'Sorry, your role does not have this permission!'
        #     }
        #     return jsonify(ret), HTTP_403_FORBIDDEN

        # Kiểm tra xem 'data' có nằm trong list files không
        if 'data' not in request.files:
            ret = {
                'status':False,
                'message':'No file part!'
            }
            return jsonify(ret), HTTP_400_BAD_REQUEST

        # Lấy file storage object
        uploaded_file = request.files['data']

        # Lấy file_name
        file_name = uploaded_file.filename.split('.')[0].split('-')

        if len(file_name) == 5:
            # Product name and version
            product = file_name[0] + '-' + file_name[1]
            product_version = int(file_name[-1])

            # cursor.execute("select top(1) * from [BKM].[dbo].[CP_Projects] where version >= "+str(product_version)+"")
            # check_version = cursor.fetchone()

            # if check_version is not None and len(check_version) > 0:
            #     ret = {
            #         'status': False,
            #         'message': 'The new version must be higher or equal to the current highest version!'
            #     }
            #     return jsonify(ret), HTTP_400_BAD_REQUEST
        else:
            ret = {
                'status': False,
                'message': 'The file name is not in the correct format!'
            }
            return jsonify(ret), HTTP_400_BAD_REQUEST

        # Initialize response json ret
        ret = {
                'status':True,
                'message':'Control plan data imported successfully!',
                "data": {}
            }

        # Set outdated of CP_Projects, CP_Project_Details, CP_Materials, CP_Control_Items has product_type = product is 1
        cursor.execute("update [BKM].[dbo].[CP_Projects] set outdated = 1 where product_type = '"+product+"'")
        cursor.execute("update [BKM].[dbo].[CP_Projects_Details] set outdated = 1 where product_type = '"+product+"'")
        cursor.execute("update [BKM].[dbo].[CP_Materials] set outdated = 1 where product_type = '"+product+"'")
        cursor.execute("update [BKM].[dbo].[CP_Control_Items] set outdated = 1 where product_type = '"+product+"'")
        cursor.commit()

        # Lấy danh sách các sheet
        xls_sheet_names = pd.ExcelFile(uploaded_file).sheet_names

        # Time import control plan data
        time_save = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        # Imported user
        username = 'test_user'

        # Duyệt qua danh sách các sheetname rồi lấy dữ liệu của từng sheetname
        for sheet_name in xls_sheet_names:
            sheet_data = pd.read_excel(uploaded_file, sheet_name=sheet_name)

            # Get control plan projects data
            control_plan_project_data = sheet_data[:6]

            # Dict contains control plan projects data
            cp_projects_data_dict = {}

            for idx, row in control_plan_project_data.iterrows():
                if idx == 1:
                    control_plan_number = row.iloc[1]
                    project_name = row.iloc[5]
                    creator = row.iloc[15]
                    official_release_date = row.iloc[18]
                    customer = row.iloc[21]

                    cp_projects_data_dict['control_plan_number'] = control_plan_number
                    cp_projects_data_dict['project_name'] = project_name
                    cp_projects_data_dict['creator'] = creator
                    cp_projects_data_dict['official_release_date'] = official_release_date
                    cp_projects_data_dict['customer'] = customer

                if idx == 2:
                    name = row.iloc[5]
                    date = row.iloc[15]
                    flow_type = row.iloc[17]

                    cp_projects_data_dict['name'] = name
                    cp_projects_data_dict['date'] = date
                    cp_projects_data_dict['flow_type'] = flow_type

                if idx == 3:
                    version = row.iloc[12]
                    organization = row.iloc[15]

                    cp_projects_data_dict['version'] = version
                    cp_projects_data_dict['organization'] = organization

                if idx == 5:
                    group_members = row.iloc[1]

                    cp_projects_data_dict['group_members'] = group_members

            project_type = 'test'
            cp_projects_data_dict['project_type'] = project_type

            print(cp_projects_data_dict)

            # Save CP_Projects data
            cursor.execute(
                    '''INSERT INTO [BKM].[dbo].[CP_Projects] VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)''',
                    cp_projects_data_dict['control_plan_number'],
                    cp_projects_data_dict['project_name'],
                    cp_projects_data_dict['flow_type'],
                    cp_projects_data_dict['project_type'],
                    cp_projects_data_dict['creator'],
                    cp_projects_data_dict['version'],
                    cp_projects_data_dict['organization'],
                    cp_projects_data_dict['date'],
                    cp_projects_data_dict['official_release_date'],
                    cp_projects_data_dict['group_members'],
                    product,
                    time_save,
                    0,
                    username
                )
            cursor.commit()

            ret['data']['control_plan_number'] = cp_projects_data_dict['control_plan_number']
            ret['data']['project_name'] = cp_projects_data_dict['project_name']
            ret['data']['flow_type'] = cp_projects_data_dict['flow_type']
            ret['data']['project_type'] = cp_projects_data_dict['project_type']
            ret['data']['creator'] = cp_projects_data_dict['creator']
            ret['data']['version'] = cp_projects_data_dict['version']
            ret['data']['organization'] = cp_projects_data_dict['organization']
            ret['data']['date'] = cp_projects_data_dict['date']
            ret['data']['official_release_date'] = cp_projects_data_dict['official_release_date']
            ret['data']['group_members'] = cp_projects_data_dict['group_members']

            # Get control plan project details, materials, control items data
            control_plan_project_details_data = sheet_data[9:]

            for idx, row in control_plan_project_details_data.iterrows():
                # --- Project details data ---
                item = row.iloc[0]

                if isNaN(item):
                    break

                item = item.split('\n')[0]

                export = row.iloc[1]
                process_section = int(row.iloc[2].split('\n')[0])
                process_number = row.iloc[3]
                process_category = row.iloc[4]
                process_name = row.iloc[5]
                critical_material = row.iloc[6] if row.iloc[6] != '\u3000' else None
                executor = row.iloc[7] if row.iloc[7] != '\u3000' else None
                tools_for_manufacturing = row.iloc[8] if row.iloc[8] != '\u3000' else None
                special_tooling = row.iloc[9] if row.iloc[9] != '\u3000' else None
                critical_process = row.iloc[10] if row.iloc[10] != '\u3000' else None
                sod_rpn = row.iloc[11] if row.iloc[11] != '\u3000' else None
                characteristics_process = row.iloc[12]
                sop_sip = row.iloc[13] if row.iloc[13] != '\u3000' else None
                record_from = row.iloc[14] if row.iloc[14] != '\u3000' else None
                special_characteristic_class = row.iloc[15] if row.iloc[15] != '\u3000' else None
                no = row.iloc[16] if row.iloc[16] != '\u3000' else None
                tolerance = row.iloc[17] if row.iloc[17] != '\u3000' else None
                checker = row.iloc[18] if row.iloc[18] != '\u3000' else None
                measurement_technique = row.iloc[19] if row.iloc[19] != '\u3000' else None
                sample_size = row.iloc[20] if row.iloc[20] != '\u3000' else None
                sample_freq = int(row.iloc[21]) if row.iloc[21] != '\u3000' else None
                freq_unit = row.iloc[22] if row.iloc[22] != '\u3000' else None
                cg = row.iloc[23] if row.iloc[23] != '\u3000' else None
                grr = row.iloc[24] if row.iloc[24] != '\u3000' else None
                cpk = row.iloc[25] if row.iloc[25] != '\u3000' else None
                ppk = row.iloc[26] if row.iloc[26] != '\u3000' else None
                control_method = row.iloc[27] if row.iloc[27] != '\u3000' else None
                reaction_plan = row.iloc[28] if row.iloc[28] != '\u3000' else None
                responsible_of_rp = row.iloc[29]
                reaction_plan_sop = row.iloc[30]
                note = row.iloc[31]
                spc_group = row.iloc[32]
                rule_id = int(row.iloc[33])
                public_board_rule_id = row.iloc[34]

                print([
                    {'rule_id': rule_id},
                    {'item': item},
                    {'export': export},
                    {'process_section': process_section},
                    {'process_number': process_number},
                    {'process_category': process_category},
                    {'process_name': process_name},
                    {'critical_material': critical_material},
                    {'executor': executor},
                    {'tools_for_manufacturing': tools_for_manufacturing},
                    {'special_tooling': special_tooling},
                    {'critical_process': critical_process},
                    {'sod_rpn': sod_rpn},
                    {'characteristics_process': characteristics_process},
                    {'sop_sip': sop_sip},
                    {'record_from': record_from},
                    {'special_characteristic_class': special_characteristic_class},
                    {'no': no},
                    {'tolerance': tolerance},
                    {'checker': checker},
                    {'measurement_technique': measurement_technique},
                    {'sample_size': sample_size},
                    {'sample_freq': sample_freq},
                    {'freq_unit': freq_unit},
                    {'cg': cg},
                    {'grr': grr},
                    {'cpk': cpk},
                    {'ppk': ppk},
                    {'control_method': control_method},
                    {'reaction_plan': reaction_plan},
                    {'responsible_of_rp': responsible_of_rp},
                    {'reaction_plan_sop': reaction_plan_sop},
                    {'note': note},
                    {'spc_group': spc_group},
                    {'public_board_rule_id': public_board_rule_id}
                ])

                cursor.execute(
                        '''INSERT INTO [BKM].[dbo].[CP_Projects_Details] VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''',
                        rule_id,
                        item,
                        export,
                        process_section,
                        process_number,
                        process_category,
                        process_name,
                        critical_material,
                        executor,
                        tools_for_manufacturing,
                        special_tooling,
                        critical_process,
                        sod_rpn,
                        characteristics_process,
                        sop_sip,
                        record_from,
                        special_characteristic_class,
                        no,
                        tolerance,
                        checker,
                        measurement_technique,
                        sample_size,
                        sample_freq,
                        freq_unit,
                        cg,
                        grr,
                        cpk,
                        ppk,
                        control_method,
                        reaction_plan,
                        responsible_of_rp,
                        reaction_plan_sop,
                        note,
                        spc_group,
                        public_board_rule_id,
                        product,
                        time_save,
                        0,
                        username
                    )
                cursor.commit()

                # --- Materials data ---
                material_category = 'VCAST-' + cp_projects_data_dict['customer']
                material_no = row.iloc[35]
                name = cp_projects_data_dict['name']
                standard = "standard"
                spc_file = row.iloc[36]

                print((material_category, material_no, name, standard, spc_file))

                cursor.execute(
                        '''INSERT INTO [BKM].[dbo].[CP_Materials] VALUES (?,?,?,?,?,?,?,?,?,?)''',
                        material_category,
                        material_no,
                        name,
                        standard,
                        spc_file,
                        rule_id,
                        product,
                        time_save,
                        0,
                        username
                    )
                cursor.commit()

                # --- Control Items Data ---
                control_item = row.iloc[38]
                target = row.iloc[39] if not isNaN(row.iloc[39]) else None
                usl = float(row.iloc[40]) if not isNaN(row.iloc[40]) and row.iloc[40] not in [None, '-', '--'] else None
                lsl = float(row.iloc[41]) if not isNaN(row.iloc[41]) and row.iloc[41] not in [None, '-', '--'] else None
                control_item_sample_size = int(row.iloc[42]) if not isNaN(row.iloc[42]) else None
                dec_point = int(row.iloc[43]) if not isNaN(row.iloc[43]) else None
                unit = row.iloc[44] if not isNaN(row.iloc[44]) else None
                default_control_chart = row.iloc[45] if not isNaN(row.iloc[45]) else None
                top_enable = row.iloc[46] if not isNaN(row.iloc[46]) else None
                t_ucl = row.iloc[47] if not isNaN(row.iloc[47]) else None
                t_lcl = row.iloc[48] if not isNaN(row.iloc[48]) else None
                down_enable = row.iloc[49] if not isNaN(row.iloc[49]) else None
                d_ucl = row.iloc[50] if not isNaN(row.iloc[50]) else None
                d_cl = row.iloc[51] if not isNaN(row.iloc[51]) else None
                d_lcl = row.iloc[52] if not isNaN(row.iloc[52]) else None
                ca_max = row.iloc[53] if not isNaN(row.iloc[53]) else None
                cp_min = row.iloc[54] if not isNaN(row.iloc[54]) else None
                cpk_min = row.iloc[55] if not isNaN(row.iloc[55]) else None
                uwl = row.iloc[56] if not isNaN(row.iloc[56]) else None
                lwl = row.iloc[57] if not isNaN(row.iloc[57]) else None

                print((control_item, target, usl, lsl, control_item_sample_size, dec_point, unit, default_control_chart, top_enable, t_ucl, t_lcl, down_enable, d_ucl, d_cl, d_lcl, ca_max, cp_min, cpk_min, uwl, lwl))

                cursor.execute(
                        '''INSERT INTO [BKM].[dbo].[CP_Control_Items] VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''',
                        control_item,
                        target,
                        usl,
                        lsl,
                        control_item_sample_size,
                        dec_point,
                        unit,
                        default_control_chart,
                        top_enable,
                        t_ucl,
                        t_lcl,
                        down_enable,
                        d_ucl,
                        d_cl,
                        d_lcl,
                        ca_max,
                        cp_min,
                        cpk_min,
                        uwl,
                        lwl,
                        rule_id,
                        product,
                        time_save,
                        0,
                        username
                    )
                cursor.commit()
        return jsonify(ret), HTTP_200_OK
    except Exception as e:
        ret = {
            'status':False,
            'message': str(e)
        }
        Systemp_log(traceback.format_exc(), "import_control_plan_data").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

# Get data
@control_plan.get('/<string:product_type>')
@swag_from('../docs/control_plan/project_data.yaml')
# @token_required_and_permissions
def get_control_plan_data(product_type):#, role, permissions):
    try:
        # Create connection
        conn = get_db_connection()
        cursor = conn.cursor()

        # # Check xem có phải Manager không?
        # if role < 100:
        #     ret = {
        #         'status':False,
        #         'message':'Sorry, permission denied!'
        #     }
        #     return jsonify(ret), HTTP_403_FORBIDDEN

        # # Check xem có permission không?
        # id_permission = NFC_HISTORY_VIEW
        # binary_number = bin(int(permissions, 16))[2:]

        # cursor.execute("select count(*) from [KnifeCNCSystem].[dbo].[Permission_Name]")
        # num_permissions = cursor.fetchone()

        # binary_number = binary_number.zfill(num_permissions[0])
        # permission_value = binary_number[-id_permission]

        # if not int(permission_value):
        #     ret = {
        #         'status':False,
        #         'message':'Sorry, your role does not have this permission!'
        #     }
        #     return jsonify(ret), HTTP_403_FORBIDDEN

        cursor.execute("select top(1) * from [BKM].[dbo].[CP_Projects] where control_plan_number = '"+product_type+"' and outdated = 0")
        control_plan_project_data = cursor.fetchone()

        if control_plan_project_data is None:
            ret = {
                'status': False,
                'message': 'Get control plan project data failed!'
            }
            return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR

        if len(control_plan_project_data) == 0:
            ret = {
                'status': True,
                'message': 'This project type not exist or has not data!',
                'data': []
            }
            return jsonify(ret), HTTP_400_BAD_REQUEST

        ret = {
            'status': True,
            'message': 'Get control plan project data successfully!',
            'data': {}
        }

        cursor.execute("select * from CP_Projects_Details where product_type = '"+product_type+"' and outdated = 0")
        control_plan_project_details_data = cursor.fetchall()

        # Get project data
        ret['data']['project_information'] = {
            'control_plan_number': control_plan_project_data[1].strip() if control_plan_project_data[1] is not None else control_plan_project_data[1],
            'project_name': control_plan_project_data[2].strip() if control_plan_project_data[2] is not None else control_plan_project_data[2],
            'flow_type': control_plan_project_data[3].strip() if control_plan_project_data[3] is not None else control_plan_project_data,
            'project_type': control_plan_project_data[4].strip() if control_plan_project_data[4] is not None else control_plan_project_data[4],
            'creator': control_plan_project_data[5],
            'version': control_plan_project_data[6],
            'organization': control_plan_project_data[7],
            'date': control_plan_project_data[8],
            'official_release_date': control_plan_project_data[9],
            'group_members': control_plan_project_data[10]
        }

        # Get project details data
        ret['data']['project_details'] = []
        for item in control_plan_project_details_data:
            ret['data']['project_details'].append({
                'rule_id': item[1],
                'item': item[2].strip() if item[2] is not None else item[2],
                'export': item[3],
                'process_section': item[4],
                'process_number': item[5].strip() if item[5] is not None else item[5],
                'process_category': item[6],
                'process_name': item[7],
                'critical_material': item[8],
                'executor': item[9],
                'tools_for_manufacturing': item[10],
                'special_tooling': item[11],
                'critical_process': item[12],
                'sod_rpn': item[13],
                'characteristics_process': item[14].strip() if item[14] is not None else item[14],
                'sop_sip': item[15],
                'record_from': item[16],
                'special_characteristics_class': item[17],
                'no': item[18].replace('\n','').strip() if item[18] is not None else item[18],
                'tolerance': item[19].replace('\n','').strip() if item[19] is not None else item[19],
                'checker': item[20].strip() if item[20] is not None else item[20],
                'measurement_technique': item[21].strip() if item[21] is not None else item[21],
                'sample_size': item[22].strip() if item[22] is not None else item[22],
                'sample_freq': item[23],
                'freq_unit': item[24].strip() if item[24] is not None else item[24],
                'cg': item[25],
                'grr': item[26],
                'cpk': item[27],
                'ppk': item[28],
                'control_method': item[29],
                'reaction_plan': item[30],
                'responsible_of_rp': item[31].strip() if item[31] is not None else item[31],
                'reaction_plan_sop': item[32].strip() if item[32] is not None else item[32],
                'note': item[33],
                'spc_group': item[34],
                'public_board_rule_id': item[35].strip() if item[35] is not None else item[35]
            })


        return jsonify(ret), HTTP_200_OK

    except Exception as e:
        ret = {
            'status':False,
            'message':'Get PFMEA project details data failed!'
        }
        Systemp_log(traceback.format_exc(), "get_project_details_data").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

@control_plan.get('/<string:product_type>/<int:rule_id>')
@swag_from('../docs/control_plan/project_data_by_rule_id.yaml')
def get_control_plan_data_by_rule_id(product_type, rule_id):#, role, permissions):
    try:
        # Create connection
        conn = get_db_connection()
        cursor = conn.cursor()

        # # Check xem có phải Manager không?
        # if role < 100:
        #     ret = {
        #         'status':False,
        #         'message':'Sorry, permission denied!'
        #     }
        #     return jsonify(ret), HTTP_403_FORBIDDEN

        # # Check xem có permission không?
        # id_permission = NFC_HISTORY_VIEW
        # binary_number = bin(int(permissions, 16))[2:]

        # cursor.execute("select count(*) from [KnifeCNCSystem].[dbo].[Permission_Name]")
        # num_permissions = cursor.fetchone()

        # binary_number = binary_number.zfill(num_permissions[0])
        # permission_value = binary_number[-id_permission]

        # if not int(permission_value):
        #     ret = {
        #         'status':False,
        #         'message':'Sorry, your role does not have this permission!'
        #     }
        #     return jsonify(ret), HTTP_403_FORBIDDEN

        cursor.execute("select top(1) * from [BKM].[dbo].[CP_Projects] where control_plan_number = '"+product_type+"' and outdated = 0")
        control_plan_project_data = cursor.fetchone()

        if control_plan_project_data is None:
            ret = {
                'status': False,
                'message': 'Get control plan project data failed!'
            }
            return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR

        if len(control_plan_project_data) == 0:
            ret = {
                'status': True,
                'message': 'This project type not exist or has not data!',
                'data': []
            }
            return jsonify(ret), HTTP_400_BAD_REQUEST

        ret = {
            'status': True,
            'data': {}
        }

        # Get data
        cursor.execute("select top(1) * from [BKM].[dbo].[CP_Materials] where product_type = '"+product_type+"' and rule_id = '"+str(rule_id)+"' and outdated = 0")
        control_plan_materials_data = cursor.fetchone()

        cursor.execute("select top(1) * from [BKM].[dbo].[CP_Control_Items] where product_type = '"+product_type+"' and rule_id = '"+str(rule_id)+"' and outdated = 0")
        control_plan_control_items_data = cursor.fetchone()

        # Create response data
        ret['data']['materials'] = None if is_query_result_empty(control_plan_materials_data) else {
            'material_category': control_plan_materials_data[1].strip() if control_plan_materials_data[1] is not None else control_plan_materials_data[1],
            'material_no': control_plan_materials_data[2].strip() if control_plan_materials_data[2] is not None else control_plan_materials_data[2],
            'name': control_plan_materials_data[3].strip() if control_plan_materials_data[3] is not None else control_plan_materials_data[3],
            'standard': control_plan_materials_data[4].strip() if control_plan_materials_data[4] is not None else control_plan_materials_data[4],
            'spc_file': control_plan_materials_data[5].strip() if control_plan_materials_data[5] is not None else control_plan_materials_data[5]
        }

        ret['data']['control_items'] = None if is_query_result_empty(control_plan_control_items_data) else {
            'control_item': control_plan_control_items_data[1].strip() if control_plan_control_items_data[1] is not None else control_plan_control_items_data[1],
            'target': control_plan_control_items_data[2].strip() if control_plan_control_items_data[2] is not None else control_plan_control_items_data[2],
            'usl': control_plan_control_items_data[3],
            'lsl': control_plan_control_items_data[4],
            'sample_size': control_plan_control_items_data[5],
            'dec_point': control_plan_control_items_data[6],
            'unit': control_plan_control_items_data[7].strip() if control_plan_control_items_data[7] is not None else control_plan_control_items_data[7],
            'default_control_chart': control_plan_control_items_data[8].strip() if control_plan_control_items_data[8] is not None else control_plan_control_items_data[8],
            'top_enable': control_plan_control_items_data[9],
            't_ucl': control_plan_control_items_data[10],
            't_cl': control_plan_control_items_data[11],
            'down_enable': control_plan_control_items_data[12],
            'd_ucl': control_plan_control_items_data[13],
            'd_cl': control_plan_control_items_data[14],
            'd_lcl': control_plan_control_items_data[15],
            'ca_max': control_plan_control_items_data[16].strip() if control_plan_control_items_data[16] is not None else control_plan_control_items_data[16],
            'cp_min': control_plan_control_items_data[17].strip() if control_plan_control_items_data[17] is not None else control_plan_control_items_data[17],
            'cpk_min': control_plan_control_items_data[18].strip() if control_plan_control_items_data[18] is not None else control_plan_control_items_data[18],
            'uwl': control_plan_control_items_data[19].strip() if control_plan_control_items_data[19] is not None else control_plan_control_items_data[19],
            'lwl': control_plan_control_items_data[20].strip() if control_plan_control_items_data[20] is not None else control_plan_control_items_data[20]
        }

        return jsonify(ret), HTTP_200_OK
    except Exception as e:
        ret = {
            'status':False,
            'message':'Get control plan project details data by rule id failed!'
        }
        Systemp_log(traceback.format_exc(), "get_project_details_data_by_rule_id").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

@control_plan.get("")
@swag_from("../docs/control_plan/get_all_control_plan_projects.yaml")
# @token_required_and_permissions
def get_all_control_plan_projects():#role, permissions):
    try:
        # Create connection
        conn = get_db_connection()
        cursor = conn.cursor()

        # # Check xem có phải Manager không?
        # if role < 1:
        #     ret = {
        #         'status':False,
        #         'message':'Sorry, permission denied!'
        #     }
        #     return jsonify(ret), HTTP_403_FORBIDDEN

        # # Check xem có permission không?
        # id_permission = BOM_MANAGER_VIEW
        # binary_number = bin(int(permissions, 16))[2:]

        # cursor.execute("select count(*) from [KnifeCNCSystem].[dbo].[Permission_Name]")
        # num_permissions = cursor.fetchone()

        # binary_number = binary_number.zfill(num_permissions[0])
        # permission_value = binary_number[-id_permission]

        # if not int(permission_value):
        #     ret = {
        #         'status':False,
        #         'message':'Sorry, your role does not have this permission!'
        #     }
        #     return jsonify(ret), HTTP_403_FORBIDDEN

        cursor.execute("select * FROM [BKM].[dbo].[CP_Projects]")
        all_records = cursor.fetchall()

        # Elif data from query is not empty
        ret = {
                'status': True,
                'message': 'Get all control plan projects data successfully!',
                'data': []
            }

        # If data from query is empty
        if is_query_result_empty(all_records):
            return jsonify(ret), HTTP_200_OK

        for item in all_records:
            ret['data'].append({
                'control_plan_number': item[1].strip() if item[1] is not None else item[1],
                'project_name': item[2].strip() if item[2] is not None else item[2],
                'flow_type': item[3].strip() if item[3] is not None else item[3],
                'project_type': item[4].strip() if item[4] is not None else item[4],
                'creator': item[5].strip() if item[5] is not None else item[5],
                'version': item[6],
                'organization': item[7].strip() if item[7] is not None else item[7],
                'date': item[8],
                'official_release_date': item[9],
                'group_members': item[10]
            })

        return jsonify(ret), HTTP_200_OK
    except Exception as e:
        ret = {
            'status':False,
            'message': str(e)
        }
        Systemp_log(traceback.format_exc(), "get_all_control_plan_projects").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()