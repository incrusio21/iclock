# Copyright (c) 2025, DAS and contributors
# For license information, please see license.txt

import frappe
from iclock.iclock.adms import COMMAND_LOG

@frappe.whitelist()
def check_fp(serial_number):
    cl = frappe.new_doc(COMMAND_LOG)
    cl.serial_number = serial_number
    cl.status = "Queued"
    cl.command = "CHECK"
    cl.save()