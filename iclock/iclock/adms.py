# Copyright (c) 2025, DAS and contributors
# For license information, please see license.txt

import json
from urllib.parse import parse_qs

import frappe
from frappe.utils import get_datetime, now, now_datetime
from iclock.iclock import get_iclock_settings

ICLOCK_MAP = {"cdata", "getrequest", "devicecmd"}
DEVICE_DOC = "Fingerprint Device"
COMMAND_LOG = "Fingerprint Command Log"
ATT_LOG = "Fingerprint Attendance Log"
OP_LOG = "Fingerprint Operation Log"

class ADMS:
    def __init__(self, args):
        self.serial_number = args.params.get("SN")
        self.table = args.params.get("table")
        self.pushver = args.params.get("pushver")

        self.body = args.get("body")

        self.fingerprint = None
        self.is_new = False
        self.check_device()
    
    def update(self, d):
        for key, value in d.items():
            self.set(key, value)

        return self

    def set(self, key, value):
        self.__dict__[key] = value
    
    def check_device(self, auto_create=False):
        if not self.serial_number:
            return "ERROR: DEVICE NOT FOUND"
        
        doc = None
        try:
            doc = frappe.get_last_doc(DEVICE_DOC, {
                "name": self.serial_number
            })
        except frappe.DoesNotExistError:
            if get_iclock_settings("auto_reg") or auto_create:
                doc = frappe.new_doc(DEVICE_DOC)
                doc.name = self.serial_number
                doc.last_push = now()
                doc.save(ignore_permissions=True)

                self.is_new = True

        if self.pushver:
            doc.push_version = self.pushver or "0.0"
            doc.ip_address = frappe.local.request.remote_addr

        self.fingerprint = doc 

    def cdata_get(self):
        if not self.fingerprint:
            self.check_device(True)

        data = ""

        attlogStamp = 'ATTLOGStamp'
        operlogStamp = 'OPERLOGStamp'
        attphotoStamp = 'ATTPHOTOStamp'
        if self.pushver:
            attlogStamp = 'ATTLOGStamp'
            operlogStamp = 'OPERLOGStamp'
            attphotoStamp = 'ATTPHOTOStamp'

        data += f"GET OPTION FROM: {self.serial_number}\r\n"
        # timestamp = int(get_datetime("2025-12-14 15:20:05").timestamp())
        # print(timestamp)
        data += f"{attlogStamp}=0\r\n"
        data += f"{operlogStamp}=0\r\n"
        data += f"{attphotoStamp}=0\r\n"
        data += f"ErrorDelay={max(30, 0)}\r\n" 
        data += f"Delay=30\n"
        data += f"TransTimes=00:00;14:05\r\n"
        data += f"TransInterval=1\r\n"
        data += f"TransFlag=1111111100\r\n"
        data += f"TimeZone=7\r\n"
        data += f"Realtime={get_iclock_settings('realtime')}\r\n"
        data += f"Encrypt={get_iclock_settings('encrypt')}"
        
        return data

    def cdata_post(self):
        voucher_type = ATT_LOG if self.table == "ATTLOG" else OP_LOG

        total = 0
        ress = "OK"
        fp_log = "create_fp_log"
        try:
            frappe.db.savepoint(fp_log)
            att = frappe.new_doc(voucher_type)
            att.serial_number = self.serial_number
            att.set_details(self.body)
            att.save(ignore_permissions=True)
        except Exception:
            if frappe.message_log:
                frappe.message_log.pop()
                
            frappe.db.rollback(save_point=fp_log)
            ress = "ERROR"

        return f"{ress}:{total}"

    def getrequest_get(self):
        if not self.fingerprint:
            return f"ERROR: SN {self.serial_number} Not Found"
        
        if self.is_new:
            return "C:1:CHECK"
        
        # get command log paling lama
        id, command = frappe.db.get_value(COMMAND_LOG, 
            {"status": "Queued", "serial_number": self.serial_number}, 
            ["name", "command"], order_by="creation asc"
        ) or ["", ""]

        # jika tidak ada command return OK 
        if not (id and command):
            return "OK"

        frappe.db.set_value(COMMAND_LOG, id, "status", "Started")
        return f"C:{id}:{command}"

    def devicecmd_post(self):
        for ress in self.body:
            ress_dict = string_to_dict(ress)
            if id := ress_dict.get("ID"):
                frappe.db.set_value(COMMAND_LOG, id, {
                    "status": "Completed",
                    "return_log": json.dumps(ress_dict)
                })

        return "OK"

    def create_or_update_command_log(self, command):
        cl = frappe.new_doc(COMMAND_LOG)
        cl.status = "Queued"
        cl.command = command
        cl.save()

def set_device_to_offline():
    frappe.db.sql("""
        UPDATE `tabFingerprint Device`
        SET status = 'Offline'
        WHERE status != 'Offline'
        AND last_activity < DATE_SUB(NOW(), INTERVAL 10 MINUTE)
    """)

def string_to_dict(s):
    if not s:
        return {}
    # parse_qs mengembalikan dict dengan list sebagai value
    parsed = parse_qs(s)
    # Ambil nilai pertama dari setiap list
    return {k: v[0] for k, v in parsed.items()}