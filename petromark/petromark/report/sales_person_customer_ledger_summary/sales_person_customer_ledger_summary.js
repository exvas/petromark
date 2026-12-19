// Copyright (c) 2026, Petromark and contributors
// For license information, please see license.txt

frappe.query_reports["Sales Person Customer Ledger Summary"] = {
	filters: [
		{
			fieldname: "company",
			label: __("Company"),
			fieldtype: "Link",
			options: "Company",
			default: frappe.defaults.get_user_default("Company"),
			reqd: 1,
		},
		{
			fieldname: "from_date",
			label: __("From Date"),
			fieldtype: "Date",
			default: frappe.datetime.add_months(frappe.datetime.get_today(), -1),
			reqd: 1,
		},
		{
			fieldname: "to_date",
			label: __("To Date"),
			fieldtype: "Date",
			default: frappe.datetime.get_today(),
			reqd: 1,
		},
		{
			fieldname: "sales_person",
			label: __("Sales Person"),
			fieldtype: "Link",
			options: "Sales Person",
		},
		{
			fieldname: "include_past_customers",
			label: __("Include Customers Previously Invoiced by this Sales Person"),
			fieldtype: "Check",
			default: 0,
			depends_on: "eval:doc.sales_person",
		},
		{
			fieldname: "party",
			label: __("Customer"),
			fieldtype: "Link",
			options: "Customer",
		},
		{
			fieldname: "customer_group",
			label: __("Customer Group"),
			fieldtype: "Link",
			options: "Customer Group",
		},
		{
			fieldname: "territory",
			label: __("Territory"),
			fieldtype: "Link",
			options: "Territory",
		},
		{
			fieldname: "assignment",
			label: __("Assignment"),
			fieldtype: "Select",
			options: ["", "Assigned", "Not Assigned"],
		},
	],

	formatter(value, row, column, data, default_formatter) {
		value = default_formatter(value, row, column, data);
		if (column.fieldname === "current_sales_person" && data && data.party && !data.current_sales_person) {
			value = `<span style="color: var(--red-500)">${__("Not Assigned")}</span>`;
		}
		if (column.fieldname === "assignment" && data && data.assignment === "Not Assigned to this Sales Person") {
			value = `<span style="color: var(--orange-500)">${value}</span>`;
		}
		return value;
	},
};
