function show_hijri(frm, field) {
	const d = frm.doc[field];
	if (!d) return frm.set_df_property(field, "description", "");
	frappe.call({
		method: "ledgerx_legal.api.get_hijri_label", args: { date: d },
		callback: (r) => frm.set_df_property(field, "description", r.message || ""),
	});
}

frappe.ui.form.on("Legal Hearing", {
	refresh(frm) {
		show_hijri(frm, "hearing_date");
		show_hijri(frm, "next_hearing_date");
		if (!frm.is_new()) {
			frm.add_custom_button(__("Send WhatsApp"), () => {
				frappe.call({
					method: "ledgerx_legal.api.send_whatsapp", type: "POST", args: { doctype: frm.doctype, name: frm.doc.name }, freeze: true,
					callback: (r) => {
						if (r.message && r.message.mode === "link") window.open(r.message.url, "_blank");
						else frappe.show_alert({ message: __("Sent"), indicator: "green" });
					},
				});
			});
		}
		if (!frm.is_new()) frappe.call({ method: "ledgerx_legal.api.log_access", type: "POST", args: { doctype: frm.doctype, name: frm.doc.name } });
	},
	hearing_date: (frm) => show_hijri(frm, "hearing_date"),
	next_hearing_date: (frm) => show_hijri(frm, "next_hearing_date"),
});
