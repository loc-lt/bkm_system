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
from datetime import datetime, timedelta

fmea = Blueprint("fmea", __name__, url_prefix="/api/v1/bkm/fmea")

def isNaN(num):
    return num != num

def convert_to_datetime(serial_date):
    # Ngày gốc của Excel (1899-12-30)
    base_date = datetime(1899, 12, 30)

    # Tính toán ngày từ số sê-ri
    converted_date = base_date + timedelta(days=serial_date)
    formatted_date = converted_date.strftime("%m/%d/%Y")

    return formatted_date

@fmea.post('/import_data')
@swag_from('../docs/fmea/import_fmea_data.yaml')
# @token_required_and_permissions
def import_fmea_data():#role, permissions):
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

        if len(file_name) == 6:
            # Product name and version
            product = file_name[0] + '-' + file_name[1] + '-' + file_name[2]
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
                'status': True,
                'message': 'FMEA data imported successfully!',
                "data": {}
            }

        # Set outdated of CP_Projects, CP_Project_Details, CP_Materials, CP_Control_Items has product_type = product is 1
        cursor.execute("update [BKM].[dbo].[PFMEA_Projects] set outdated = 1 where product_type = '"+product+"'")
        cursor.execute("update [BKM].[dbo].[PFMEA_Projects_Details] set outdated = 1 where product_type = '"+product+"'")
        cursor.commit()

        # Lấy danh sách các sheet
        xls_sheet_names = pd.ExcelFile(uploaded_file).sheet_names

        # Time import control plan data
        time_save = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        # Imported user
        username = 'test_user'

        # Duyệt qua danh sách các sheetname rồi lấy dữ liệu của từng sheetname
        for sheet_name in xls_sheet_names:
            sheet_data = pd.read_excel(uploaded_file, sheet_name=sheet_name)

            # Get control plan projects data
            fmea_project_data = sheet_data[:6]

            # Dict contains control plan projects data
            fmea_projects_data_dict = {}

            for idx, row in fmea_project_data.iterrows():
                fmea_projects_data_dict['flow_type'] = 'Official Release'

                if idx == 0:
                    fmea_type = row.iloc[0]
                    fmea_projects_data_dict['fmea_type'] = fmea_type

                if idx == 1:
                    project_name = row.iloc[6]
                    version = row.iloc[11]
                    rd2_number = row.iloc[1]
                    start_version_date = convert_to_datetime(row.iloc[19])
                    official_release_date = row.iloc[15]

                    fmea_projects_data_dict['project_name'] = project_name
                    fmea_projects_data_dict['version'] = version
                    fmea_projects_data_dict['rd2_number'] = rd2_number
                    fmea_projects_data_dict['start_version_date'] = start_version_date
                    fmea_projects_data_dict['official_release_date'] = official_release_date if not isNaN(official_release_date) else '2025-03-01'

                if idx == 2:
                    rd2_version = row.iloc[1]
                    fmea_id = row.iloc[6]
                    original_man = row.iloc[11]

                    fmea_projects_data_dict['rd2_version'] = rd2_version
                    fmea_projects_data_dict['fmea_id'] = fmea_id
                    fmea_projects_data_dict['original_man'] = original_man

                if idx == 3:
                    parts_name = row.iloc[1]
                    original_date = row.iloc[11]
                    customer = row.iloc[6]

                    fmea_projects_data_dict['parts_name'] = parts_name
                    fmea_projects_data_dict['original_date'] = convert_to_datetime(original_date)
                    fmea_projects_data_dict['customer'] = customer

                if idx == 4:
                    customer_drawing = row.iloc[1]
                    key_dates = row.iloc[6]
                    update_member = row.iloc[11]

                    fmea_projects_data_dict['customer_drawing'] = customer_drawing
                    fmea_projects_data_dict['key_dates'] = convert_to_datetime(key_dates)
                    fmea_projects_data_dict['update_member'] = update_member

                if idx == 5:
                    latest_version_date = row.iloc[11]
                    team_member = row.iloc[1]

                    fmea_projects_data_dict['latest_version_date'] = convert_to_datetime(latest_version_date)
                    fmea_projects_data_dict['team_member'] = team_member

            print(fmea_projects_data_dict)

            cursor.execute(
                    '''INSERT INTO [BKM].[dbo].[PFMEA_Projects] VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''',
                    fmea_projects_data_dict['fmea_id'],
                    fmea_projects_data_dict['project_name'],
                    fmea_projects_data_dict['flow_type'],
                    fmea_projects_data_dict['fmea_type'],
                    int(fmea_projects_data_dict['version']),
                    fmea_projects_data_dict['rd2_number'],
                    fmea_projects_data_dict['parts_name'],
                    str(fmea_projects_data_dict['rd2_version']),
                    fmea_projects_data_dict['original_date'],
                    fmea_projects_data_dict['original_man'],
                    fmea_projects_data_dict['customer'],
                    fmea_projects_data_dict['latest_version_date'],
                    fmea_projects_data_dict['official_release_date'],
                    fmea_projects_data_dict['customer_drawing'],
                    fmea_projects_data_dict['team_member'],
                    fmea_projects_data_dict['key_dates'],
                    fmea_projects_data_dict['start_version_date'],
                    fmea_projects_data_dict['update_member'],
                    product,
                    time_save,
                    0,
                    username
                )
            cursor.commit()

            ret['data']['fmea_id'] = fmea_projects_data_dict['fmea_id']
            ret['data']['project_name'] = fmea_projects_data_dict['project_name']
            ret['data']['flow_type'] = fmea_projects_data_dict['flow_type']
            ret['data']['fmea_type'] = fmea_projects_data_dict['fmea_type']
            ret['data']['version'] = fmea_projects_data_dict['version']
            ret['data']['original_man'] = fmea_projects_data_dict['original_man']
            ret['data']['latest_revision_date'] = fmea_projects_data_dict['latest_version_date']
            ret['data']['official_release_date'] = fmea_projects_data_dict['official_release_date']
            ret['data']['team_member'] = fmea_projects_data_dict['team_member']
            ret['data']['update_member'] = fmea_projects_data_dict['update_member']

            # Get control plan project details, materials, control items data
            fmea_project_details_data = sheet_data[8:]

            for idx, row in fmea_project_details_data.iterrows():
                # --- Project details data ---
                item = row.iloc[0]

                if isNaN(item):
                    break

                process_number = row.iloc[1]
                process = row.iloc[2]
                sub_process = row.iloc[3]
                process_requirements = row.iloc[4]
                process_function = row.iloc[5]
                expected_tasks = row.iloc[6]
                failure_effect = row.iloc[7] if not isNaN(row.iloc[7]) else None
                severity = row.iloc[8]
                potential_failure_mode = row.iloc[9]
                failure_cause = row.iloc[10]
                prevention_control = row.iloc[11] if not isNaN(row.iloc[11]) else None
                occurrence = row.iloc[12]
                detection_controls = row.iloc[13]
                detection = row.iloc[14]
                risk_priority_number = row.iloc[15] if not isNaN(row.iloc[15]) else None
                action_priority = row.iloc[16] if not isNaN(row.iloc[16]) else None
                special_characteristic = row.iloc[17] if not isNaN(row.iloc[17]) else None
                prevention_action = row.iloc[18] if not isNaN(row.iloc[18]) else None
                detection_action = row.iloc[19] if not isNaN(row.iloc[19]) else None
                responsible_person_name = row.iloc[20] if not isNaN(row.iloc[20]) else None
                target_completion_date = row.iloc[21] if not isNaN(row.iloc[21]) else None
                status = row.iloc[22] if not isNaN(row.iloc[22]) else None
                action = row.iloc[23] if not isNaN(row.iloc[23]) else None
                completion_date = row.iloc[24] if not isNaN(row.iloc[24]) else None
                severity_after_action = row.iloc[25] if not isNaN(row.iloc[25]) else None
                occurrence_after_action = row.iloc[26] if not isNaN(row.iloc[26]) else None
                detection_after_action = row.iloc[27] if not isNaN(row.iloc[27]) else None
                rpn_after_action = row.iloc[28] if not isNaN(row.iloc[28]) else None
                ap_after_action = row.iloc[29] if not isNaN(row.iloc[29]) else None
                rpn = row.iloc[30] if not isNaN(row.iloc[30]) else None
                remarks = row.iloc[31] if not isNaN(row.iloc[31]) else None
                material_no = row.iloc[32] if not isNaN(row.iloc[32]) else None
                rule_id = row.iloc[33] if not isNaN(row.iloc[33]) else None
                public_board_rule_id = row.iloc[34] if not isNaN(row.iloc[34]) else None

                print([
                    {'rule_id': (type(rule_id), rule_id)},
                    {'item': (type(item), item)},
                    {'process_number': (type(process_number), process_number)},
                    {'process': (type(process), process)},
                    {'sub_process': (type(sub_process), sub_process)},
                    {'process_requirements': (type(process_requirements), process_requirements)},
                    {'process_function': (type(process_function), process_function)},
                    {'expected_tasks': (type(expected_tasks), expected_tasks)},
                    {'failure_effect': (type(failure_effect), failure_effect)},
                    {'severity': (type(severity), severity)},
                    {'potential_failure_mode': (type(potential_failure_mode), potential_failure_mode)},
                    {'failure_cause': (type(failure_cause), failure_cause)},
                    {'prevention_control': (type(prevention_control), prevention_control)},
                    {'occurrence': (type(occurrence), occurrence)},
                    {'detection_controls': (type(detection_controls), detection_controls)},
                    {'detection': (type(detection), detection)},
                    {'risk_priority_number': (type(risk_priority_number), risk_priority_number)},
                    {'action_priority': (type(action_priority), action_priority)},
                    {'special_characteristic': (type(special_characteristic), special_characteristic)},
                    {'prevention_action': (type(prevention_action), prevention_action)},
                    {'detection_action': (type(detection_action), detection_action)},
                    {'responsible_person_name': (type(responsible_person_name), responsible_person_name)},
                    {'target_completion_date': (type(target_completion_date), target_completion_date)},
                    {'status': (type(status), status)},
                    {'action': (type(action), action)},
                    {'completion_date': (type(completion_date), completion_date)},
                    {'severity_after_action': (type(severity_after_action), severity_after_action)},
                    {'occurrence_after_action': (type(occurrence_after_action), occurrence_after_action)},
                    {'detection_after_action': (type(detection_after_action), detection_after_action)},
                    {'rpn_after_action': (type(rpn_after_action), rpn_after_action)},
                    {'ap_after_action': (type(ap_after_action), ap_after_action)},
                    {'rpn': (type(rpn), rpn)},
                    {'remarks': (type(remarks), remarks)},
                    {'material_no': (type(material_no), material_no)},
                    {'public_board_rule_id': (type(public_board_rule_id), public_board_rule_id)}
                ])

                cursor.execute(
                        '''INSERT INTO [BKM].[dbo].[PFMEA_Projects_Details](item, process_number, process, sub_process, process_requirements, process_function, expected_tasks, failure_effect, severity, potential_failure_mode, failure_cause, prevention_control, occurrence, detection_controls, detection, risk_priority_number, action_priority, special_characteristic, prevention_action, detection_action, responsible_person_name, target_completion_date, status, action, completion_date, severity_after_action, occurrence_after_action, detection_after_action, rpn_after_action, ap_after_action, rpn, remarks, material_no, rule_id, public_board_rule_id, product_type, time_save, outdated, username) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''',
                        item,
                        process_number,
                        process,
                        sub_process,
                        process_requirements,
                        process_function,
                        expected_tasks,
                        failure_effect,
                        severity,
                        potential_failure_mode,
                        failure_cause,
                        prevention_control,
                        occurrence,
                        detection_controls,
                        detection,
                        risk_priority_number,
                        action_priority,
                        special_characteristic,
                        prevention_action,
                        detection_action,
                        responsible_person_name,
                        target_completion_date,
                        status,
                        action,
                        completion_date,
                        severity_after_action,
                        occurrence_after_action,
                        detection_after_action,
                        rpn_after_action,
                        ap_after_action,
                        rpn,
                        remarks,
                        material_no,
                        rule_id,
                        public_board_rule_id,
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
        Systemp_log(traceback.format_exc(), "import_fmea_data").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

# Get data
@fmea.get('/<string:fmea_id>')
@swag_from('../docs/fmea/project_data.yaml')
# @token_required_and_permissions
def get_control_plan_data(fmea_id):#, role, permissions):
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

        cursor.execute("select top(1) * from [BKM].[dbo].[PFMEA_Projects] where fmea_id = '"+fmea_id+"' and outdated = 0")
        fmea_project_data = cursor.fetchone()

        if fmea_project_data is None:
            ret = {
                'status': False,
                'message': 'Get control plan project data failed!'
            }
            return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR

        if len(fmea_project_data) == 0:
            ret = {
                'status': True,
                'message': 'This project type not exist or has not data!',
                'data': []
            }
            return jsonify(ret), HTTP_400_BAD_REQUEST

        ret = {
            'status': True,
            'message': 'Get fema project data successfully!',
            'data': {}
        }

        cursor.execute("select * from [BKM].[dbo].[PFMEA_Projects_Details] where product_type = '"+fmea_id+"' and outdated = 0")
        fmea_project_details_data = cursor.fetchall()

        # Get project data
        ret['data']['project_information'] = {
            'project_name': fmea_project_data[2].strip() if fmea_project_data[2] is not None else fmea_project_data[2],
            'version': fmea_project_data[5],
            'rd2_number': fmea_project_data[6].strip() if fmea_project_data[6] is not None else fmea_project_data[6],
            'parts_name': fmea_project_data[8].strip() if fmea_project_data[8] is not None else fmea_project_data[8],
            'rd2_version': fmea_project_data[9].strip() if fmea_project_data[9] is not None else fmea_project_data[9],
            'original_date': fmea_project_data[10],
            'original_man': fmea_project_data[11],
            'customer': fmea_project_data[12].strip() if fmea_project_data[12] is not None else fmea_project_data[12],
            'latest_version_date': fmea_project_data[13],
            'customer_drawing': fmea_project_data[15].strip() if fmea_project_data[15] is not None else fmea_project_data[15],
            'team_member': fmea_project_data[16],
            'key_dates': fmea_project_data[17],
            'start_version_date': fmea_project_data[19],
            'update_member': fmea_project_data[20]
        }

        # Get project details data
        ret['data']['project_details'] = []
        for item in fmea_project_details_data:
            ret['data']['project_details'].append({
                'item': item[1].strip() if item[1] is not None else item[1],
                'process_number': item[2],
                'process': item[3].strip() if item[3] is not None else item[3],
                'sub_process': item[4],
                'process_requirements': item[5],
                'process_function': item[6],
                'expected_tasks': item[7],
                'failure_effect': item[8],
                'severity': item[9],
                'potential_failure_mode': item[10],
                'failure_cause': item[11],
                'prevention_control': item[12],
                'occurrence': item[13],
                'detection_controls': item[14],
                'detection': item[15],
                'risk_priority_number': item[16],
                'action_priority': item[17].strip() if item[17] is not None else item[17],
                'special_characteristic': item[18],
                'prevention_action': item[19],
                'detection_action': item[20],
                'responsible_person_name': item[21],
                'target_completion_date': item[22],
                'status': item[23],
                'action': item[24],
                'completion_date': item[25],
                'severity_after_action': item[26],
                'occurrence_after_action': item[27],
                'detection_after_action': item[28],
                'rpn_after_action': item[29],
                'ap_after_action': item[30].strip() if item[30] is not None else item[30],
                'rpn': item[31],
                'remarks': item[32],
                'material_no': item[33],
                'rule_id': item[34],
                'public_board_rule_id': item[35]
            })

        return jsonify(ret), HTTP_200_OK

    except Exception as e:
        ret = {
            'status':False,
            'message':'Get PFMEA project details data failed!'
        }
        Systemp_log(traceback.format_exc(), "get_fmea_project_details_data").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

@fmea.get("")
@swag_from("../docs/fmea/get_all_fmea_projects.yaml")
# @token_required_and_permissions
def get_all_fmea_projects():#role, permissions):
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

        cursor.execute("select * FROM [BKM].[dbo].[PFMEA_Projects]")
        all_records = cursor.fetchall()

        # Elif data from query is not empty
        ret = {
                'status': True,
                'message': 'Get all fmea projects data successfully!',
                'data': []
            }

        # If data from query is empty
        if is_query_result_empty(all_records):
            return jsonify(ret), HTTP_200_OK

        for item in all_records:
            ret['data'].append({
                'fmea_id': item[1].strip() if item[1] is not None else item[1],
                'project_name': item[2].strip() if item[2] is not None else item[2],
                'flow_type': item[3].strip() if item[3] is not None else item[3],
                'fmea_type': item[4].strip() if item[4] is not None else item[4],
                'version': item[5],
                'original_man': item[10],
                'latest_revision_date': item[12],
                'official_release_date': item[13],
                'team_member': item[15],
                'update_member': item[18],
            })

        return jsonify(ret), HTTP_200_OK
    except Exception as e:
        ret = {
            'status':False,
            'message': str(e)
        }
        Systemp_log(traceback.format_exc(), "get_all_fmea_projects").append_new_line()
        return jsonify(ret), HTTP_500_INTERNAL_SERVER_ERROR
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()