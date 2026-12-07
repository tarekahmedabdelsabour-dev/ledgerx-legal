frappe.query_reports["Matter Profitability"] = {
	filters: [
		{ fieldname: "matter", label: __("Matter"), fieldtype: "Link", options: "Legal Matter" },
		{ fieldname: "group_by", label: __("Group By"), fieldtype: "Select", options: "Matter\nLawyer", default: "Matter" },
	],
};
