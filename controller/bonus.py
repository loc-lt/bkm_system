from constants.http_status_code import *
from flask import Blueprint, app, request, jsonify
from werkzeug.security import check_password_hash, generate_password_hash
from flask_jwt_extended import jwt_required, create_access_token, create_refresh_token, get_jwt_identity
from flasgger import swag_from
from database import *
from error_handle import *
import traceback
import pandas as pd
from flask import *
from openpyxl import load_workbook,styles
from openpyxl.styles import Color, Fill, Border, Side
import io
import datetime
from utils.database import *
from utils.validators import *
from controller.auth_middleware import *
from constants.permission_code import *
from utils.database import *

bonus = Blueprint("bonus", __name__, url_prefix="/api/v1/bonus")

@bonus.get("/productivity_in_shift")
@swag_from("../docs/bonus/productivity_in_shift.yaml")
def get_productivity_in_shift():
    try:
        # Create connection
        conn = get_db_connection_1()
        cursor = conn.cursor()

        datalog = pd.read_sql("select [Worker_Code],[Machine_CNC].[Line_no],[Machine],[Machine_CNC].Function_Code,[TimeIn],[TimeOut] from [BonusCalculation].[dbo].[Machine_History] left join Machine_CNC on ([Machine_History].Machine = Machine_CNC.OP1 or [Machine_History].Machine = Machine_CNC.OP2) where [Status] = '1' group by [Worker_Code],[Machine_CNC].[Line_no],[Machine],[TimeIn],[TimeOut],[Machine_CNC].Function_Code",conn)
        datamc = pd.read_sql("select Machineno, Line_no,Function_Code from Machine_CNC group by Machineno, Line_no,Function_Code ",conn)
        sanluong = []
        dataSL = pd.DataFrame()

        for i in range(len(datalog)):
            manv = datalog.loc[i,"Worker_Code"]
            timein = datalog.loc[i,"TimeIn"].strftime('%Y-%m-%d %H:%M:%S')
            line = datalog.loc[i,"Line_no"]
            if len(str(datalog.loc[i,"TimeOut"])) < 5:
                timeout = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            else:
                timeout = datalog.loc[i,"TimeOut"].strftime('%Y-%m-%d %H:%M:%S')

            if datalog.loc[i,"Function_Code"] == 'GC3x5' or str(datalog.loc[i,"Function_Code"]) == '003x5' or str(datalog.loc[i,"Function_Code"]) == '004x5' or str(datalog.loc[i,"Function_Code"]) == '3121x5':
                dataSL = pd.read_sql("select SL.Worker_code, SL.Line_no,Worker_Manager.Worker_name, ISNULL(Qty1*2, 0) AS Qty1 from (SELECT MH.Worker_code, MC.[Line_no], MC.Machineno COLLATE SQL_Latin1_General_CP1_CI_AS AS Machineno, MC.Pos_product COLLATE SQL_Latin1_General_CP1_CI_AS AS Pos_product, SL.Qty1 FROM Machine_History MH LEFT JOIN Machine_CNC MC ON MH.machine = MC.OP1 OR MH.machine = MC.OP2 LEFT JOIN (SELECT [Machineno] COLLATE SQL_Latin1_General_CP1_CI_AS AS Machineno, Pos_product COLLATE SQL_Latin1_General_CP1_CI_AS AS Pos_product, SUM(CASE WHEN (Pos_product ='B' OR Pos_product ='D') THEN 1 ELSE 0 END) AS Qty1 FROM LinkedServer857.[GC].[dbo].[CNC] WHERE (Pos_product ='B' OR Pos_product ='D') AND TimeoutCNC2 >= '"+timein+"' AND TimeoutCNC2 <= '"+timeout+"' and TimeoutCNC2 is not NULL GROUP BY [Machineno], Pos_product) AS SL ON MC.Machineno = SL.Machineno AND MC.Pos_product = SL.Pos_product WHERE (MC.Pos_product ='B' OR MC.Pos_product ='D') and MC.Function_Code in ('GC3x5', '003x5','004x5', '3121x5') AND  MH.TimeIn>= (select timein from dbo.laythoigian() where [Worker_Code] = '"+manv+"') GROUP BY MH.Worker_code, MC.line_no, MC.Machineno, MC.Pos_product, SL.Qty1) as SL left join [BonusCalculation].[dbo].Worker_Manager on SL.Worker_code = Worker_Manager.Worker_code   where SL.Worker_code = '"+manv+"' and Line_no ='"+line+"' order by Machineno, SL.Pos_product",conn)
            if str(datalog.loc[i,"Function_Code"]) == 'TAYRUAx5':
                dataSL = pd.read_sql("select SL.Worker_code, SL.Line_no,Worker_Manager.Worker_name, ISNULL(Qty1, 0) AS Qty1 from [dbo].[tayruax5]('"+timein+"','"+timeout+"','"+manv+"' ) as SL left join Worker_Manager on SL.Worker_code = Worker_Manager.Worker_code   where SL.Worker_code = '"+manv+"' and Line_no ='"+line+"'  order by Machineno, SL.Pos_product",conn)
            if str(datalog.loc[i,"Function_Code"]) == 'OP3x5'  :
                dataSL = pd.read_sql("select SL.Worker_code, SL.Line_no,Worker_Manager.Worker_name, ISNULL(Qty1, 0) AS Qty1 from [dbo].[op3]('"+timein+"','"+timeout+"','"+manv+"' ) as SL left join Worker_Manager on SL.Worker_code = Worker_Manager.Worker_code   where SL.Worker_code = '"+manv+"' and Line_no ='"+line+"'  order by Machineno, SL.Pos_product",conn)
            if str(datalog.loc[i,"Function_Code"]) in ('3121GT','004GT','003GT')  :
                dataSL = pd.read_sql("select SL.Worker_code, SL.Line_no,Worker_Manager.Worker_name, ISNULL(Qty1, 0) AS Qty1 from [dbo].[cncGT]('"+timein+"','"+timeout+"','"+manv+"' ) as SL left join Worker_Manager on SL.Worker_code = Worker_Manager.Worker_code   where SL.Worker_code = '"+manv+"' and Line_no ='"+line+"'  order by Machineno, SL.Pos_product",conn)

            sanluong.append(dataSL)
        if not sanluong:
            datatrong = {
            "Worker_code": [213295],
            "Line_no": ["1"],
            "Worker_name": ["HuynhDat"],
            "Qty1": [0]
            }

            sanluong.append(pd.DataFrame(datatrong))
        sanluong_tong = pd.concat(sanluong, ignore_index=True)

        data3 = sanluong_tong.groupby(['Worker_code', 'Line_no', 'Worker_name', 'Qty1']).size().reset_index()
        data5 = data3.groupby(['Worker_code', 'Line_no','Worker_name'])['Qty1'].sum().reset_index()
        target = pd.read_sql("  select [Function_Code] ,[Target_8] ,[Target] FROM [BonusCalculation].[dbo].[Function_Manager]",conn)
        target003 = target.loc[target['Function_Code'] == '003x5', 'Target'].values[0]
        target004 = target.loc[target['Function_Code'] == '004x5', 'Target'].values[0]
        target3121 = target.loc[target['Function_Code'] == '3121x5', 'Target'].values[0]
        targetMC103 = target.loc[target['Function_Code'] == 'MC103', 'Target'].values[0]
        targetMC109 = target.loc[target['Function_Code'] == 'MC109', 'Target'].values[0]
        targetMC110 = target.loc[target['Function_Code'] == 'MC110', 'Target'].values[0]
        targetMC43 = target.loc[target['Function_Code'] == 'MC43', 'Target'].values[0]
        targetMC46 = target.loc[target['Function_Code'] == 'MC46', 'Target'].values[0]
        targetMC72 = target.loc[target['Function_Code'] == 'MC72', 'Target'].values[0]
        target3121GT = target.loc[target['Function_Code'] == '3121GT', 'Target'].values[0]
        target004GT = target.loc[target['Function_Code'] == '004GT', 'Target'].values[0]
        target003GT = target.loc[target['Function_Code'] == '003GT', 'Target'].values[0]


        data2 = datamc.merge(data5, on='Line_no', how='left')[['Machineno', 'Line_no', 'Worker_name', 'Qty1', 'Function_Code']].fillna('')
        data2['Qty1'] = data2['Qty1'].replace('', 0)
        data2['Qty1'] = data2['Qty1'].astype(int)
        data2['Qty1'] = data2.apply(lambda x:   f"{x['Qty1']}/{target003}" if x['Function_Code'] in ['003x5', '004x5'] else
                                                f"{x['Qty1']}/{target3121}" if x['Function_Code'] == '3121x5' else
                                                f"{x['Qty1']}/{targetMC103}" if x['Line_no'] == 'MC103' else
                                                f"{x['Qty1']}/{targetMC109}" if x['Line_no'] == 'MC109' else
                                                f"{x['Qty1']}/{targetMC110}" if x['Line_no'] == 'MC110' else
                                                f"{x['Qty1']}/{targetMC43}" if x['Line_no'] == 'MC43' else
                                                f"{x['Qty1']}/{targetMC46}" if x['Line_no'] == 'MC46' else
                                                f"{x['Qty1']}/{targetMC72}" if x['Line_no'] == 'MC72' else
                                                f"{x['Qty1']}/{target004GT}" if x['Function_Code'] == '004GT' else
                                                f"{x['Qty1']}/{target003GT}" if x['Function_Code'] == '003GT' else
                                                f"{x['Qty1']}/{target3121GT}" if x['Function_Code'] == '3121GT' else x['Qty1'], axis=1)

        tenmay = ['SET1','SET2','SET3','SET4','SET5','SET6','SET7','SET8','SET9','SET10','SET11','SET12','SET13','OP3','3121 GT','004 GT','003 GT']
        edata = {}
        ret = {
            'status': True,
            'message': 'Get productivity in shift successfully!',
            'data': []
        }

        for tm in range(len(tenmay)):
            edata[str(tm)] = {
                "set":tenmay[tm],
                "data":[]
            }
            for i in range(len(data2)):
                if data2.loc[i,"Machineno"] == tenmay[tm]:
                    edata[str(tm)]["data"].append({
                        "line":data2.loc[i,"Line_no"],
                        "worker-name":data2.loc[i,"Worker_name"],
                        "quantity":data2.loc[i,"Qty1"]
                    })

        for idx in edata:
            temp_dict = {}

            temp_dict['index'] = int(idx)
            temp_dict['set'] = edata[idx]['set']
            temp_dict['quantity-details'] = edata[idx]['data']

            ret['data'].append(temp_dict)

        return jsonify(ret), HTTP_200_OK
    except Exception as e:
        ret = {
            "status": False,
            "message": "Get productivity in shift failed!"
        }
        Systemp_log(traceback.format_exc(), "productivity_in_shift").append_new_line()
        return jsonify(ret), 500
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

# Lịch sử
@bonus.post("/history/shift_exit")
@swag_from("../docs/bonus/shift_exit_history.yaml")
def get_shift_exit_():
    try:
        # Create connection
        conn = get_db_connection_1()
        cursor = conn.cursor()

        # Get time_start, time_end
        time_start = request.json['day-start']
        time_end = request.json['day-end']

        print("with a as (SELECT TOP (10000) [Date],[Process],[Quantity_daily].[Worker_code],Worker_Manager.Worker_Name,[Line_no],[Quantity],[NG],Sub,[Bonus_after],[Shift],[Reasonlogout],[Note] FROM [BonusCalculation].[dbo].[Quantity_daily] join Worker_Manager on [Quantity_daily].Worker_code = Worker_Manager.Worker_Code where [Date] >='"+time_start+"' and [Date]<='"+time_end+"' group by Worker_Manager.Worker_Name,[Quantity_daily].[Worker_code],[Process],[Line_no],[Date],[Quantity],[NG],[Bonus_after],Sub, [Shift],[Reasonlogout],[Note] ), b as (  SELECT [Line_no], [Function_Manager].Target_8,  [Function_Manager].[Target] FROM [BonusCalculation].[dbo].[Machine_CNC] LEFT JOIN [BonusCalculation].[dbo].[Function_Manager]  ON CASE   WHEN LEFT([Machine_CNC].Line_no, 2) = 'MC'  THEN [Machine_CNC].Line_no  ELSE [Machine_CNC].Function_Code  END = [Function_Manager].Function_Code GROUP BY [Line_no], [Function_Manager].Target_8, [Function_Manager].[Target]) select a.*, CASE   WHEN a.shift = 12 THEN b.Target   WHEN a.shift = 8 THEN b.Target_8   ELSE NULL  END AS Target from a left join b on a.[Line_no] = b.[Line_no]")
        cursor.execute("with a as (SELECT TOP (10000) [Date],[Process],[Quantity_daily].[Worker_code],Worker_Manager.Worker_Name,[Line_no],[Quantity],[NG],Sub,[Bonus_after],[Shift],[Reasonlogout],[Note] FROM [BonusCalculation].[dbo].[Quantity_daily] join Worker_Manager on [Quantity_daily].Worker_code = Worker_Manager.Worker_Code where [Date] >='"+time_start+"' and [Date]<='"+time_end+"' group by Worker_Manager.Worker_Name,[Quantity_daily].[Worker_code],[Process],[Line_no],[Date],[Quantity],[NG],[Bonus_after],Sub, [Shift],[Reasonlogout],[Note] ), b as (  SELECT [Line_no], [Function_Manager].Target_8,  [Function_Manager].[Target] FROM [BonusCalculation].[dbo].[Machine_CNC] LEFT JOIN [BonusCalculation].[dbo].[Function_Manager]  ON CASE   WHEN LEFT([Machine_CNC].Line_no, 2) = 'MC'  THEN [Machine_CNC].Line_no  ELSE [Machine_CNC].Function_Code  END = [Function_Manager].Function_Code GROUP BY [Line_no], [Function_Manager].Target_8, [Function_Manager].[Target]) select a.*, CASE   WHEN a.shift = 12 THEN b.Target   WHEN a.shift = 8 THEN b.Target_8   ELSE NULL  END AS Target from a left join b on a.[Line_no] = b.[Line_no]")

        all_records = cursor.fetchall()

        if is_query_result_empty(all_records):
            ret = {
                'status': False,
                'message': 'Not exist data!'
            }
            return jsonify(ret), HTTP_400_BAD_REQUEST

        ret = {
            'status': True,
            'message': 'Get shift exit history successfully!',
            'data': []
        }

        for item in all_records:
            ret['data'].append({
                'date': item[0],
                'process': item[1],
                'worker-code': item[2],
                'worker-name': item[3],
                'line': item[4],
                'quantity': item[5],
                'ng': item[6],
                'sub': item[7],
                'bonus-after': item[8],
                'shift': item[9],
                'logout-reason': item[10],
                'note': item[11],
                'target': item[12]
            })

        return jsonify(ret), HTTP_200_OK
    except Exception as e:
        ret = {
            "status": False,
            "message": "Get shift exit history failed!"
        }
        Systemp_log(traceback.format_exc(), "shift_exit_history").append_new_line()
        return jsonify(ret), 500
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

# Lịch sử quét máy
@bonus.post("/history/machine_scanning")
@swag_from("../docs/bonus/machine_scanning_history.yaml")
def get_machine_scanning_history():
    try:
        # Create connection
        conn = get_db_connection_1()
        cursor = conn.cursor()

        # Get time_start, time_end
        time_start = request.json['day-start']
        time_end = request.json['day-end']

        print("select [MCHistory_id] as id,[Date],Worker_Manager.Worker_Name,[Machine_History].[Worker_Code],Machine_CNC.Line_no, [Machine] ,[TimeIn],[TimeOut],case when [Status] = 1 then N'Chưa thoát' else N'Đã thoát' end as [Status] from [Machine_History] left join Machine_CNC on ([Machine_History].Machine = Machine_CNC.OP1 or [Machine_History].Machine = Machine_CNC.OP2 ) left join Worker_Manager on Machine_History.Worker_Code = Worker_Manager.Worker_Code where [Date] >='"+time_start+"' and [Date] <='"+time_end+"' and left(machine,2)='mc' group by [Date],Worker_Manager.Worker_Name,[Machine_History].[Worker_Code],Machine_CNC.Line_no, [Machine] ,[TimeIn],[TimeOut],[Status], [MCHistory_id]")
        cursor.execute("select [MCHistory_id] as id,[Date],Worker_Manager.Worker_Name,[Machine_History].[Worker_Code],Machine_CNC.Line_no, [Machine] ,[TimeIn],[TimeOut],case when [Status] = 1 then N'Chưa thoát' else N'Đã thoát' end as [Status] from [Machine_History] left join Machine_CNC on ([Machine_History].Machine = Machine_CNC.OP1 or [Machine_History].Machine = Machine_CNC.OP2 ) left join Worker_Manager on Machine_History.Worker_Code = Worker_Manager.Worker_Code where [Date] >='"+time_start+"' and [Date] <='"+time_end+"' and left(machine,2)='mc' group by [Date],Worker_Manager.Worker_Name,[Machine_History].[Worker_Code],Machine_CNC.Line_no, [Machine] ,[TimeIn],[TimeOut],[Status], [MCHistory_id]")

        all_records = cursor.fetchall()

        if is_query_result_empty(all_records):
            ret = {
                'status': False,
                'message': 'Not exist data!'
            }
            return jsonify(ret), HTTP_400_BAD_REQUEST

        ret = {
            'status': True,
            'message': 'Get login history successfully!',
            'data': []
        }

        for item in all_records:
            ret['data'].append({
                'id': item[0],
                'date': item[1],
                'worker-code': item[3],
                'worker-name': item[2],
                'line': item[4],
                'machine': item[5],
                'time-in': item[6].strftime('%Y-%m-%d %H:%M:%S') if item[6] is not None else item[6],
                'time-out': item[7].strftime('%Y-%m-%d %H:%M:%S') if item[7] is not None else item[7],
                'status': item[8]
            })

        return jsonify(ret), HTTP_200_OK
    except Exception as e:
        ret = {
            "status": False,
            "message": "Get machine scanning history failed!"
        }
        Systemp_log(traceback.format_exc(), "machine_scanning_history").append_new_line()
        return jsonify(ret), 500
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

# Cập nhật lịch sử quét máy
@bonus.put("/history/machine_scanning")
@swag_from("../docs/bonus/update_machine_scanning_history.yaml")
@token_required_and_permissions
def update_machine_scanning_history(role, permissions):
    try:
        # Create 2 connection
        conn = get_db_connection()
        cursor = conn.cursor()

        conn1 = get_db_connection_1()
        cursor1 = conn1.cursor()

        # Check xem có phải Manager không?
        if role < 100:
            ret = {
                'status':False,
                'message':'Sorry, permission denied!'
            }
            return jsonify(ret), HTTP_403_FORBIDDEN

        # Check xem có permission không?
        id_permission = BONUS_LAYOUT_X5_VIEW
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

        # Get id, confirm_password
        id = request.json['id']
        confirm_password = request.json['password']
        worker_code = request.json['worker-code']

        if confirm_password == 'VCAST1234':
            cursor1.execute("update [BonusCalculation].[dbo].[Machine_History] set Worker_Code = '"+ worker_code +"' where MCHistory_id ='"+ id +"'")
            cursor1.commit()

            ret = {
                'status': True,
                'message': 'Update machine scanning data successfully!',
                'data': {
                    'id': id,
                    'worker-code': worker_code
                }
            }

            return jsonify(ret), HTTP_200_OK
        else:
            ret = {
                'status': False,
                'message': 'Incorrect password!'
            }
            return json(ret), HTTP_400_BAD_REQUEST
    except Exception as e:
        ret = {
            "status": False,
            "message": "Update machine scanning history failed!"
        }
        Systemp_log(traceback.format_exc(), "update_machine_scanning_history").append_new_line()
        return jsonify(ret), 500
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

        if cursor1:
            cursor1.close()
        if conn1:
            conn1.close()

# Lịch sử hàng NG
@bonus.post("/history/ng_product")
@swag_from("../docs/bonus/ng_product_history.yaml")
def get_ng_product_history():
    try:
        # Create connection
        conn = get_db_connection_1()
        cursor = conn.cursor()

        # Get datetime_start, datetime_end
        day_start = request.json['day-start']
        day_end = request.json['day-end']
        time_start = request.json['time-start']
        time_end = request.json['time-end']

        datetime_start = day_start + " " + time_start
        datetime_end = day_end + " " + time_end

        print("select Id, Manager_Code, Worker_Code, Worker_Name, Product_Code, Error_Code, Error_Detail, CNCorQC, Line_No, Num_Subtraction, Time_Error, Time_Save from [BonusCalculation].[dbo].[NG_Products_History] where Time_save  >='"+datetime_start+"' and Time_save <='"+datetime_end+"'")
        cursor.execute("select Id, Manager_Code, Worker_Code, Worker_Name, Product_Code, Error_Code, Error_Detail, CNCorQC, Line_No, Num_Subtraction, Time_Error, Time_Save from [BonusCalculation].[dbo].[NG_Products_History] where Time_save  >='"+datetime_start+"' and Time_save <='"+datetime_end+"'")

        all_records = cursor.fetchall()

        if is_query_result_empty(all_records):
            ret = {
                'status': False,
                'message': 'Not exist data!'
            }
            return jsonify(ret), HTTP_400_BAD_REQUEST

        ret = {
            'status': True,
            'message': 'Get ng product history successfully!',
            'data': []
        }

        for item in all_records:
            ret['data'].append({
                'id': item[0],
                'manager-code': item[1],
                'worker-code': item[2],
                'worker-name': item[3],
                'barcode': item[4],
                'error-code': item[5],
                'error-detail': item[6],
                'cnc-qc': item[7],
                'line': item[8],
                'num-subtraction': item[9],
                'time-error': item[10],
                'time-check': item[11]
            })

        return jsonify(ret), HTTP_200_OK
    except Exception as e:
        ret = {
            "status": False,
            "message": "Get ng product history failed!"
        }
        Systemp_log(traceback.format_exc(), "ng_product_history").append_new_line()
        return jsonify(ret), 500
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

# Lịch sử chạy máy
@bonus.post("/history/machine_running")
@swag_from("../docs/bonus/machine_running_history.yaml")
def get_machine_running_history():
    try:
        # Create connection
        conn = get_db_connection_1()
        cursor = conn.cursor()

        # Get time_start, time_end
        time_start = request.json['day-start']
        time_end = request.json['day-end']

        print("select * from gc.dbo.CycleHis where cast(CycleEnd as date) >='"+time_start+"' and cast(CycleEnd as date) <='"+time_end+"' order by id")
        cursor.execute("select * from gc.dbo.CycleHis where cast(CycleEnd as date) >='"+time_start+"' and cast(CycleEnd as date) <='"+time_end+"' order by id")

        all_records = cursor.fetchall()

        if is_query_result_empty(all_records):
            ret = {
                'status': False,
                'message': 'Not exist data!'
            }
            return jsonify(ret), HTTP_400_BAD_REQUEST

        ret = {
            'status': True,
            'message': 'Get machine running history successfully!',
            'data': []
        }

        for item in all_records:
            ret['data'].append({
                'id': item[0],
                'machine-name': item[1],
                'program-no': item[2],
                'cycle-start': item[3],
                'cycle-end': item[4],
                'mode': item[5]
            })

        return jsonify(ret), HTTP_200_OK
    except Exception as e:
        ret = {
            "status": False,
            "message": "Get machine running history failed!"
        }
        Systemp_log(traceback.format_exc(), "machine_running_history").append_new_line()
        return jsonify(ret), 500
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

@bonus.post('/ng_product/download')
@swag_from('../docs/bonus/ng_product_download.yaml')
def download_ng_product_history():
    try:
        # Create 2 connection
        conn = get_db_connection()
        cursor = conn.cursor()

        conn1 = get_db_connection_1()
        cursor1 = conn1.cursor()

        # Get datetime_start, datetime_end
        day_start = request.json['day-start']
        day_end = request.json['day-end']
        time_start = request.json['time-start']
        time_end = request.json['time-end']

        datetime_start = day_start + " " + time_start
        datetime_end = day_end + " " + time_end

        # # Get datetime_start, datetime_end
        # datetime_start = request.json['datetime-start']
        # datetime_end = request.json['datetime-end']

        if len(datetime_start.split(":")) > 2:  # Kiểm tra nếu có phần dư :ss
            datetime_start = datetime_start.rsplit(":", 1)[0]

        datetime_start_str = datetime.datetime.strptime(datetime_start, "%Y-%m-%d %H:%M")
        wb_sample = load_workbook('static/form/sampleNG.xlsx')

        sheet = wb_sample["Sheet1"]
        border = Border(left=Side(style='thin'), right=Side(style='thin'), top=Side(style='thin'), bottom=Side(style='thin'))
        df = pd.read_sql("SELECT *,cast(Time_save as date) as Time_save_date FROM [BonusCalculation].[dbo].[NG_Products_History]  where Time_save  >='"+datetime_start+"' and Time_save  <='"+datetime_end+"'",conn1)

        chuyen3121 = ['1-2','3-4','5-6','7-8','9-10','11-12','13-14','15-16','17-18','19-20']
        chuyen003 = ['1+2','3+4','5+6','7+8']
        chuyen004 = ['50+51','48+49','44+45','40+41','42+43','46+47','37+38','35-36','33-34']
        chuyenOP3_3121 = ['MC43','MC46','MC109','MC110']
        chuyenOP3_004 = ['MC103']
        chuyenOP3_003 = ['MC72']
        chuyenGT_3121 = ['21','22']
        chuyenGT_004 = ['39']
        chuyenGT_003 = ['9']

        for i in range(len(df)):
            sheet.cell(6+i,1).value = datetime_start_str.strftime("%Y-%m-%d")
            sheet.cell(6+i,2).value = 1 if df.loc[i,"Time_Save"].strftime("%H:%M:%S") > "08:00:00" and df.loc[i,"Time_Save"].strftime("%H:%M:%S") <= "20:00:00" else 2
            sheet.cell(6+i,3).value = df.loc[i,"CNCorQC"]

            sheet.cell(6+i,4).value = df.loc[i,"Worker_Name"]
            if df.loc[i,"Line_No"] in chuyen3121:
                sheet.cell(6+i,5).value = 'A2303121'
            elif df.loc[i,"Line_No"] in chuyen003:
                sheet.cell(6+i,5).value = 'A2012003'
            elif df.loc[i,"Line_No"] in chuyen004:
                sheet.cell(6+i,5).value = 'A2012004'
            elif df.loc[i,"Line_No"] in chuyenOP3_3121:
                sheet.cell(6+i,5).value = 'A2303121 OP3'
            elif df.loc[i,"Line_No"] in chuyenOP3_004:
                sheet.cell(6+i,5).value = 'A2012004 OP3'
            elif df.loc[i,"Line_No"] in chuyenGT_3121:
                sheet.cell(6+i,5).value = 'A2303121 GT'
            elif df.loc[i,"Line_No"] in chuyenOP3_003:
                sheet.cell(6+i,5).value = 'A2012003 OP3'
            elif df.loc[i,"Line_No"] in chuyenGT_004:
                sheet.cell(6+i,5).value = 'A2012004 GT'
            elif df.loc[i,"Line_No"] in chuyenGT_003:
                sheet.cell(6+i,5).value = 'A2012003 GT'
            else:
                sheet.cell(6+i,5).value = ''

            sheet.cell(6+i,6).value = df.loc[i, "Line_No"].replace("+", "-")
            sheet.cell(6+i,7).value = '1'
            sheet.cell(6+i,8).value = df.loc[i,"Num_Subtraction"]
            sheet.cell(6+i,9).value = df.loc[i,"Error_Code"]
            sheet.cell(6+i,10).value = df.loc[i,"Error_Location"]
            sheet.cell(6+i,11).value = df.loc[i,"Error_Detail"]
            sheet.cell(6+i,13).value = df.loc[i,"Error_Reason"]
            sheet.cell(6+i,14).value = df.loc[i,"Error_Fix"]
            sheet.cell(6+i,16).value = df.loc[i,"Error_Note"]

            sheet.cell(6+i,1).border = border
            sheet.cell(6+i,2).border = border
            sheet.cell(6+i,3).border = border
            sheet.cell(6+i,4).border = border
            sheet.cell(6+i,5).border = border
            sheet.cell(6+i,6).border = border
            sheet.cell(6+i,7).border = border
            sheet.cell(6+i,8).border = border
            sheet.cell(6+i,9).border = border
            sheet.cell(6+i,10).border = border
            sheet.cell(6+i,12).border = border
            sheet.cell(6+i,13).border = border
            sheet.cell(6+i,15).border = border
            sheet.cell(6+i,16).border = border

        output = io.BytesIO()

        # add headers
        wb_sample.save(output)
        output.seek(0)

        return Response(output, mimetype="application/ms-excel",
                        headers={"Content-Disposition": f"attachment;filename=GC_Hangphe_{datetime_start}.xls"})
    except Exception as e:
        ret = {
            "status": False,
            "message": "Download NG product history failed!"
        }
        Systemp_log(traceback.format_exc(), "download_ng_product_history").append_new_line()
        return jsonify(ret), 500
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

# Cài đặt mục tiêu
@bonus.get("/target")
@swag_from("../docs/bonus/target_setting.yaml")
@token_required_and_permissions
def get_target_setting(role, permissions):
    try:
        # Create 2 connection
        conn = get_db_connection()
        cursor = conn.cursor()

        conn1 = get_db_connection_1()
        cursor1 = conn1.cursor()

        # Check xem có phải Manager không?
        if role < 100:
            ret = {
                'status':False,
                'message':'Sorry, permission denied!'
            }
            return jsonify(ret), HTTP_403_FORBIDDEN

        # Check xem có permission không?
        id_permission = BONUS_LAYOUT_X5_VIEW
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

        print("select [Function_Code] ,[Target_8] ,[Target] FROM [BonusCalculation].[dbo].[Function_Manager]")
        cursor1.execute("select [Function_Code] ,[Target_8] ,[Target] FROM [BonusCalculation].[dbo].[Function_Manager]")

        all_records = cursor1.fetchall()

        if is_query_result_empty(all_records):
            ret = {
                'status': False,
                'message': 'Not exist data!'
            }
            return jsonify(ret), HTTP_400_BAD_REQUEST

        ret = {
            'status': True,
            'message': 'Get target setting successfully!',
            'data': []
        }

        for item in all_records:
            ret['data'].append({
                'product-code': item[0],
                'target-8': item[1],
                'target-12': item[2]
            })

        return jsonify(ret), HTTP_200_OK
    except Exception as e:
        ret = {
            "status": False,
            "message": "Get target setting failed!"
        }
        Systemp_log(traceback.format_exc(), "target_setting").append_new_line()
        return jsonify(ret), 500
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

        if cursor1:
            cursor1.close()
        if conn1:
            conn1.close()

@bonus.put("/target")
@swag_from("../docs/bonus/update_target_setting.yaml")
@token_required_and_permissions
def update_target_setting(role, permissions):
    try:
        # Create 2 connection
        conn = get_db_connection()
        cursor = conn.cursor()

        conn1 = get_db_connection_1()
        cursor1 = conn1.cursor()

        # Check xem có phải Manager không?
        if role < 100:
            ret = {
                'status':False,
                'message':'Sorry, permission denied!'
            }
            return jsonify(ret), HTTP_403_FORBIDDEN

        # Check xem có permission không?
        id_permission = BONUS_LAYOUT_X5_VIEW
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

        # Get id, confirm_password
        confirm_password = request.json['password']
        product_code = request.json['product-code']
        new_target = request.json['new-target']
        shift = request.json['shift']

        if confirm_password == 'VCAST1234':
            if shift == 8:
                cursor1.execute("update [BonusCalculation].[dbo].[Function_Manager] set Target_8 = '"+new_target+"' where Function_Code = '"+product_code+"' ")
                cursor1.commit()
            elif shift == 12:
                cursor1.execute("update [BonusCalculation].[dbo].[Function_Manager] set Target = '"+new_target+"' where Function_Code = '"+product_code+"' ")
                cursor1.commit()
            else:
                temp_ret = {
                    'status': False,
                    'message': 'The value of shift is 8 or 12!'
                }

                return jsonify(temp_ret), HTTP_400_BAD_REQUEST

            ret = {
                'status': True,
                'message': 'Update target setting successfully!',
                'data': {
                    'product-code': product_code,
                    'new-target': new_target
                }
            }

            return jsonify(ret), HTTP_200_OK
        else:
            ret = {
                'status': False,
                'message': 'Incorrect password!'
            }
            return json(ret), HTTP_400_BAD_REQUEST
    except Exception as e:
        ret = {
            "status": False,
            "message": "Update target setting failed!"
        }
        Systemp_log(traceback.format_exc(), "update_target_setting_history").append_new_line()
        return jsonify(ret), 500
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

        if cursor1:
            cursor1.close()
        if conn1:
            conn1.close()

import openpyxl
from openpyxl import load_workbook,styles
from openpyxl.styles import Alignment
from openpyxl.styles import Color, Fill, Border, Side
from openpyxl.styles import Font, PatternFill

@bonus.post('/<string:workshop>/download')
@swag_from('../docs/bonus/bonus_download.yaml')
# @token_required_and_permissions
def download_bonus(workshop):#, role, permissions):
    try:
        # Create 2 connection
        conn = get_db_connection()
        cursor = conn.cursor()

        conn1 = get_db_connection_1()
        cursor1 = conn1.cursor()

        # # Check xem có phải Manager không?
        # if role < 100:
        #     ret = {
        #         'status':False,
        #         'message':'Sorry, permission denied!'
        #     }
        #     return jsonify(ret), HTTP_403_FORBIDDEN

        # # Check xem có permission không?
        # id_permission = BONUS_LAYOUT_X5_VIEW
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

        # Get datetime_start, datetime_end
        date_start = request.json['date-start']
        date_end = request.json['date-end']

        wb_sample = load_workbook('static/form/sample.xlsx')
        sheet=wb_sample["X5"]
        sheet1=wb_sample["Bonus"]
        my_red = openpyxl.styles.colors.Color(rgb='00ff9999')
        my_green = openpyxl.styles.colors.Color(rgb='0088ff88')

        my_fill = openpyxl.styles.fills.PatternFill(patternType='solid', fgColor=my_red)
        border = Border(left=Side(style='thin'), right=Side(style='thin'), top=Side(style='thin'), bottom=Side(style='thin'))

        df = pd.read_sql("with a as (select CASE  WHEN [OP1] = [OP2] THEN [OP2] ELSE CONCAT([OP1], '-', [OP2]) END AS Machine, [Line_no]  FROM [BonusCalculation].[dbo].[Machine_CNC] group by CASE  WHEN [OP1] = [OP2] THEN [OP2] ELSE CONCAT([OP1], '-', [OP2]) END,[Line_no]), b as ( SELECT Worker_Manager.Worker_Name,[Quantity_daily].[Worker_code],a.Machine,[Quantity_daily].[Line_no],[Date],[Quantity],[NG],[Sub] ,[Bonus],[Bonus_after],[Function_code],[Shift],[Reasonlogout],[Note] ,[Shift_no] FROM [BonusCalculation].[dbo].[Quantity_daily] join [BonusCalculation].dbo.Worker_Manager on [Quantity_daily].Worker_code = Worker_Manager.Worker_Code left join a on [Quantity_daily].Line_no = a.[Line_no] where [Date] >='"+date_start+"' and [Date]<='"+date_end+"'), c as  (  SELECT [Line_no], [Function_Manager].Target_8,  [Function_Manager].[Target] FROM [BonusCalculation].[dbo].[Machine_CNC] LEFT JOIN [BonusCalculation].[dbo].[Function_Manager]  ON CASE   WHEN LEFT([Machine_CNC].Line_no, 2) = 'MC'  THEN [Machine_CNC].Line_no  ELSE [Machine_CNC].Function_Code  END = [Function_Manager].Function_Code GROUP BY [Line_no], [Function_Manager].Target_8, [Function_Manager].[Target]) select b.*, CASE   WHEN b.shift = 12 THEN c.Target   WHEN b.shift = 8 THEN c.Target_8   ELSE NULL  END AS Target from b left join c on b.[Line_no] = c.[Line_no]",conn1)

        df1 = pd.read_sql("select worker_code,Worker_Name,process,SUM(Quantity) as Quantity,sum(NG) as NG,sum(Bonus_after) as Bonus_after from (select [Date],[Process],table1.[Worker_code],table1.Worker_Name,[Line_no],sum([Quantity]) as Quantity ,sum ([NG]) as NG, sum([Bonus_after]) as Bonus_after from( SELECT [Date],[Process],[Quantity_daily].[Worker_code],Worker_Manager.Worker_Name,[Line_no],Quantity ,NG, Bonus_after FROM [BonusCalculation].[dbo].[Quantity_daily] join Worker_Manager on [Quantity_daily].Worker_code = Worker_Manager.Worker_Code where [Date] >='"+date_start+"' and [Date]<='"+date_end+"' group by Worker_Manager.Worker_Name,[Quantity_daily].[Worker_code],[Process],[Line_no],[Date],Quantity ,NG, Bonus_after) as table1 group by table1.Worker_Name,table1.[Worker_code],table1.[Process],table1.[Line_no],table1.[Date]) as abc group by Worker_code,Process,Worker_Name",conn1)

        df1 = pd.read_sql("with a as (select CASE  WHEN [OP1] = [OP2] THEN [OP2] ELSE CONCAT([OP1], '-', [OP2]) END AS Machine, [Line_no]  FROM [BonusCalculation].[dbo].[Machine_CNC] group by CASE  WHEN [OP1] = [OP2] THEN [OP2] ELSE CONCAT([OP1], '-', [OP2]) END,[Line_no]), b as ( SELECT Worker_Manager.Worker_Name,[Quantity_daily].[Worker_code],a.Machine,[Quantity_daily].[Line_no],[Date],[Quantity],[NG],[Sub] ,[Bonus],[Bonus_after],[Function_code],[Shift],[Reasonlogout],[Note] ,[Shift_no] FROM [BonusCalculation].[dbo].[Quantity_daily] join [BonusCalculation].dbo.Worker_Manager on [Quantity_daily].Worker_code = Worker_Manager.Worker_Code left join a on [Quantity_daily].Line_no = a.[Line_no] where [Date] >='"+date_start+"' and [Date]<='"+date_end+"'), c as  (  SELECT [Line_no], [Function_Manager].Target_8,  [Function_Manager].[Target] FROM [BonusCalculation].[dbo].[Machine_CNC] LEFT JOIN [BonusCalculation].[dbo].[Function_Manager]  ON CASE   WHEN LEFT([Machine_CNC].Line_no, 2) = 'MC'  THEN [Machine_CNC].Line_no  ELSE [Machine_CNC].Function_Code  END = [Function_Manager].Function_Code GROUP BY [Line_no], [Function_Manager].Target_8, [Function_Manager].[Target]), d as ( select b.*, CASE   WHEN b.shift = 12 THEN c.Target   WHEN b.shift = 8 THEN c.Target_8   ELSE NULL  END AS Target from b left join c on b.[Line_no] = c.[Line_no])  select d.worker_code, d.Worker_Name, sum(d.Quantity) as Quantity, sum(d.NG) as NG, sum(d.Bonus_after) as Bonus_after from d group by d.Worker_code, d.Worker_Name",conn1)

        chuyen3121 = ['1-2','3-4','5-6','7-8','9-10','11-12','13-14','15-16','17-18','19-20']
        chuyen003 = ['1+2','3+4','5+6','7+8']
        chuyen004 = ['50+51','48+49','44+45','40+41','42+43','46+47','37+38','35-36','33-34']
        chuyenOP3_3121 = ['MC43','MC46','MC109','MC110']
        chuyenOP3_004 = ['MC103']
        chuyenOP3_003 = ['MC72']
        chuyenGT_3121 = ['21','22']
        chuyenGT_004 = ['39']
        chuyenGT_003 = ['9']

        for i in range(len(df)):
            sheet.cell(2+i,1).value = df.loc[i,"Date"]
            sheet.cell(2+i,2).value = df.loc[i,"Shift_no"]
            sheet.cell(2+i,3).value = df.loc[i,"Machine"]
            sheet.cell(2+i,4).value = df.loc[i,"Line_no"].replace("+", "-")
            if df.loc[i,"Line_no"] in chuyen3121:
                sheet.cell(2+i,5).value = 'A2303121'
            elif df.loc[i,"Line_no"] in chuyen003:
                sheet.cell(2+i,5).value = 'A2012003'
            elif df.loc[i,"Line_no"] in chuyen004:
                sheet.cell(2+i,5).value = 'A2012004'
            elif df.loc[i,"Line_no"] in chuyenOP3_3121:
                sheet.cell(2+i,5).value = 'A2303121 OP3'
            elif df.loc[i,"Line_no"] in chuyenOP3_004:
                sheet.cell(2+i,5).value = 'A2012004 OP3'
            elif df.loc[i,"Line_no"] in chuyenGT_3121:
                sheet.cell(2+i,5).value = 'A2303121 GT'
            elif df.loc[i,"Line_no"] in chuyenOP3_003:
                sheet.cell(2+i,5).value = 'A2012003 OP3'
            elif df.loc[i,"Line_no"] in chuyenGT_004:
                sheet.cell(2+i,5).value = 'A2012004 GT'
            elif df.loc[i,"Line_no"] in chuyenGT_003:
                sheet.cell(2+i,5).value = 'A2012003 GT'
            else:
                sheet.cell(2+i,5).value = ''

            sheet.cell(2+i,6).value = df.loc[i,"Worker_Name"]
            sheet.cell(2+i,7).value = df.loc[i,"Worker_code"]
            sheet.cell(2+i,8).value = df.loc[i,"Target"]
            sheet.cell(2+i,9).value = df.loc[i,"Quantity"]
            sheet.cell(2+i,10).value = df.loc[i,"NG"]
            sheet.cell(2+i,11).value = df.loc[i,"Sub"]
            sheet.cell(2+i,12).value = df.loc[i,"Bonus"]
            sheet.cell(2+i,13).value = df.loc[i,"Bonus_after"]
            sheet.cell(2+i,14).value = df.loc[i,"Note"]

            try:
                if df.loc[i,"NG"] > 0:
                    sheet.cell(2+i, 10).font = Font(color="FF0000")  # gias tri NG Màu đỏ
            except:
                pass

            try:
                if df.loc[i,"Quantity"] < df.loc[i,"Target"]:
                    sheet.cell(2+i, 9).font = Font(color="FF0000")  # giá tri NG Màu đỏ
            except:
                pass

            try:
                if df.loc[i,"Sub"] > 0:
                    sheet.cell(2+i, 11).font = Font(color="FF0000")  # giá tri NG Màu đỏ
            except:
                pass
            try:
                if df.loc[i,"Bonus_after"] <= 0:
                    sheet.cell(2+i, 13).font = Font(color="FF0000")  # giá tri NG Màu đỏ
            except:
                pass
            try:
                if int(df.loc[i,"Bonus"]) == 0:
                    sheet.cell(2+i,12).fill = my_fill
            except:
                sheet.cell(2+i,8).fill = my_fill

            sheet.cell(2+i,1).border = border
            sheet.cell(2+i,2).border = border
            sheet.cell(2+i,3).border = border
            sheet.cell(2+i,4).border = border
            sheet.cell(2+i,5).border = border
            sheet.cell(2+i,6).border = border
            sheet.cell(2+i,7).border = border
            sheet.cell(2+i,8).border = border
            sheet.cell(2+i,9).border = border
            sheet.cell(2+i,10).border = border
            sheet.cell(2+i,11).border = border
            sheet.cell(2+i,12).border = border
            sheet.cell(2+i,13).border = border
            sheet.cell(2+i,14).border = border

        sheet1.insert_rows(2,len(df1))
        for i in range(len(df1)):
            sheet1.cell(2+i,1).value = i+1
            sheet1.cell(2+i,2).value = df1.loc[i,"worker_code"]
            sheet1.cell(2+i,3).value = df1.loc[i,"Worker_Name"]
            sheet1.cell(2+i,4).value = df1.loc[i,"Quantity"]
            sheet1.cell(2+i,5).value = df1.loc[i,"NG"]
            sheet1.cell(2+i,6).value = df1.loc[i,"Bonus_after"]

            if df1.loc[i,"NG"] > 0:
                sheet1.cell(2+i,5).font = Font(color="FF0000")  # giá tri NG Màu đỏ

            sheet1.cell(2+i,1).border = border
            sheet1.cell(2+i,2).border = border
            sheet1.cell(2+i,3).border = border
            sheet1.cell(2+i,4).border = border
            sheet1.cell(2+i,5).border = border
            sheet1.cell(2+i,6).border = border

        output = io.BytesIO()

        # add headers
        wb_sample.save(output)
        output.seek(0)

        return Response(output, mimetype="application/ms-excel",
                        headers={"Content-Disposition": "attachment;filename=GC_Data.xls"})
    except Exception as e:
        ret = {
            "status": False,
            "message": "Download bonus failed!"
        }
        Systemp_log(traceback.format_exc(), "download_bonus").append_new_line()
        return jsonify(ret), 500
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

        if cursor1:
            cursor1.close()
        if conn1:
            conn1.close()