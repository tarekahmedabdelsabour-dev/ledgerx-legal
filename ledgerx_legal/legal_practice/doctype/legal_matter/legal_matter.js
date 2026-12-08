frappe.ui.form.on("Legal Matter", {
	refresh(frm) {
		if (frm.is_new()) {
			frm.add_custom_button(__("Create from CRM"), () => {
				const d = new frappe.ui.Dialog({
					title: __("Create from CRM"),
					fields: [
						{ fieldname: "doctype", fieldtype: "Select", label: __("Type"), options: "CRM Deal\nCRM Lead", default: "CRM Deal", reqd: 1 },
						{ fieldname: "name", fieldtype: "Dynamic Link", label: __("Record"), options: "doctype", reqd: 1 },
					],
					primary_action_label: __("Create"),
					primary_action(v) {
						frappe.call({
							method: "ledgerx_legal.api.create_matter_from_crm", type: "POST", args: v, freeze: true,
							callback: (r) => { d.hide(); r.message && frappe.set_route("Form", "Legal Matter", r.message); },
						});
					},
				});
				d.show();
			});
			return;
		}
		frm.add_custom_button(__("Open chat room"), () => {
			frappe.call({
				method: "ledgerx_legal.api.open_matter_chat", type: "POST", args: { matter: frm.doc.name }, freeze: true,
				callback: (r) => r.message && window.open(
					"/raven" + (r.message.workspace ? "/" + encodeURIComponent(r.message.workspace) + "/" + encodeURIComponent(r.message.channel) : ""), "_blank"),
			});
		}, __("Actions"));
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
