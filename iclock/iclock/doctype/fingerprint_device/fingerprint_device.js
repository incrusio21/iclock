// Copyright (c) 2025, DAS and contributors
// For license information, please see license.txt

frappe.ui.form.on("Fingerprint Device", {
	refresh(frm) {
        if(!frm.doc.__is_local){
            frm.add_custom_button(__("Check"), () => {
                frappe.call({
                    method: "iclock.utils.command_list.check_fp",
                    args: {
                        serial_number: frm.doc.name
                    }
                })
            });
        }
	},
});
