frappe.ui.form.on("Legal Trust Transaction", {
	refresh(frm) {
		if (frm.is_new()) return;
		frappe.call({ method: "ledgerx_legal.api.log_access", type: "POST", args: { doctype: frm.doctype, name: frm.doc.name } });
		if (frm.doc.status === "Draft") {
			frm.add_custom_button(__("Post Transaction"), () => {
				frappe.call({
					method: "ledgerx_legal.api.post_trust_transaction", type: "POST", args: { name: frm.doc.name }, freeze: true,
					callback: () => frm.reload_doc(),
				});
			}).addClass("btn-primary");
		}
	},
});
