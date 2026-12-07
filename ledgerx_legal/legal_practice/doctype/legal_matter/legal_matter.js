frappe.ui.form.on("Legal Matter", {
	refresh(frm) {
		if (frm.is_new()) return;
		frappe.call({ method: "ledgerx_legal.api.log_access", type: "POST", args: { doctype: frm.doctype, name: frm.doc.name } });
		frm.add_custom_button(__("Invoice Time and Expenses"), () => {
			frappe.call({
				method: "ledgerx_legal.api.invoice_matter_time", type: "POST", args: { matter: frm.doc.name },
				freeze: true,
				callback: (r) => r.message && frappe.set_route("Form", "Sales Invoice", r.message),
			});
		}, __("Actions"));
		frm.add_custom_button(__("Export Matter"), () => {
			frappe.call({
				method: "ledgerx_legal.api.export_matter", type: "POST", args: { matter: frm.doc.name }, freeze: true,
				callback: (r) => {
					const blob = new Blob([JSON.stringify(r.message, null, 2)], { type: "application/json" });
					const a = document.createElement("a");
					a.href = URL.createObjectURL(blob);
					a.download = frm.doc.name + ".json";
					a.click();
				},
			});
		}, __("Actions"));
	},
});
