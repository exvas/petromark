# Copyright (c) 2026, Petromark and contributors
# For license information, please see license.txt

"""Customer Ledger Summary where the Customer master decides who owns a customer.

The standard report's Sales Person filter also matches every customer the sales
person ever invoiced, so a customer handed over from one sales person to another
keeps showing under both. Here a customer belongs to the sales people in its own
Sales Team, and the report shows that current owner beside the sales person of
the customer's last invoice, so a stale assignment is easy to spot.
"""

import frappe
from frappe import _, qb

from erpnext.accounts.report.customer_ledger_summary.customer_ledger_summary import (
	PartyLedgerSummaryReport,
)

NOT_THIS_SALES_PERSON = "Not Assigned to this Sales Person"


class SalesPersonCustomerLedgerSummary(PartyLedgerSummaryReport):
	def get_party_conditions(self, doctype):
		# Let the parent build everything except the sales person condition.
		sales_person = self.filters.pop("sales_person", None)
		conditions = super().get_party_conditions(doctype)
		self.filters.sales_person = sales_person

		if sales_person:
			sales_team = qb.DocType("Sales Team")
			customers = (
				qb.from_(sales_team)
				.select(sales_team.parent)
				.where(sales_team.parenttype == "Customer")
				.where(sales_team.sales_person.isin(sales_person))
			)
			if frappe.utils.cint(self.filters.include_past_customers):
				sales_invoice = qb.DocType("Sales Invoice")
				customers += (
					qb.from_(sales_team)
					.join(sales_invoice)
					.on(sales_team.parent == sales_invoice.name)
					.select(sales_invoice.customer)
					.where(sales_team.parenttype == "Sales Invoice")
					.where(sales_invoice.docstatus == 1)
					.where(sales_team.sales_person.isin(sales_person))
				)
			conditions.append(doctype.name.isin(customers))

		return conditions

	def get_columns(self):
		columns = super().get_columns()
		extra = [
			{
				"label": _("Current Sales Person"),
				"fieldname": "current_sales_person",
				"fieldtype": "Data",
				"width": 160,
			},
			{
				"label": _("Last Invoice Sales Person"),
				"fieldname": "last_invoice_sales_person",
				"fieldtype": "Data",
				"width": 160,
			},
			{
				"label": _("Last Invoice Date"),
				"fieldname": "last_invoice_date",
				"fieldtype": "Date",
				"width": 100,
			},
		]
		if self.filters.sales_person:
			extra.append(
				{"label": _("Assignment"), "fieldname": "assignment", "fieldtype": "Data", "width": 200}
			)

		territory_idx = next(i for i, c in enumerate(columns) if c["fieldname"] == "territory")
		return columns[: territory_idx + 1] + extra + columns[territory_idx + 1 :]

	def get_data(self):
		data = super().get_data()
		if not data:
			return data

		parties = [row.party for row in data]
		current = self.get_current_sales_persons(parties)
		last_invoice = self.get_last_invoice_sales_persons(parties)
		selected = set(self.filters.sales_person or [])

		out = []
		for row in data:
			owners = current.get(row.party, [])
			row.current_sales_person = ", ".join(owners)
			last = last_invoice.get(row.party) or {}
			row.last_invoice_sales_person = last.get("sales_person")
			row.last_invoice_date = last.get("posting_date")

			if selected:
				row.assignment = "Assigned" if selected.intersection(owners) else NOT_THIS_SALES_PERSON

			is_assigned = bool(selected.intersection(owners)) if selected else bool(owners)
			if self.filters.assignment == "Assigned" and not is_assigned:
				continue
			if self.filters.assignment == "Not Assigned" and is_assigned:
				continue
			out.append(row)

		return out

	def get_current_sales_persons(self, parties):
		rows = frappe.get_all(
			"Sales Team",
			filters={"parenttype": "Customer", "parent": ("in", parties)},
			fields=["parent", "sales_person"],
			order_by="parent, idx",
		)
		current = {}
		for row in rows:
			current.setdefault(row.parent, []).append(row.sales_person)
		return current

	def get_last_invoice_sales_persons(self, parties):
		"""Sales person of each customer's latest submitted invoice up to To Date."""
		rows = frappe.db.sql(
			"""
			SELECT si.customer, si.posting_date,
				(SELECT st.sales_person FROM `tabSales Team` st
				 WHERE st.parent = si.name AND st.parenttype = 'Sales Invoice'
				 ORDER BY st.idx LIMIT 1) AS sales_person
			FROM `tabSales Invoice` si
			WHERE si.docstatus = 1 AND si.company = %(company)s
				AND si.posting_date <= %(to_date)s AND si.customer IN %(parties)s
			ORDER BY si.customer, si.posting_date DESC, si.creation DESC
			""",
			{"company": self.filters.company, "to_date": self.filters.to_date, "parties": parties},
			as_dict=True,
		)
		last = {}
		for row in rows:
			last.setdefault(row.customer, row)
		return last


def execute(filters=None):
	args = {
		"party_type": "Customer",
		"naming_by": ["Selling Settings", "cust_master_name"],
	}
	return SalesPersonCustomerLedgerSummary(filters).run(args)
