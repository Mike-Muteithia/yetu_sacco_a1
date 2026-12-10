import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import datetime
import services


class ReportsFrame(tk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent)
        self.controller = controller
        self.member_map = {}

        # Header
        header_frame = tk.Frame(self, bg="#1f3a5f", padx=15, pady=10)
        header_frame.pack(fill="x")
        tk.Label(
            header_frame,
            text="SACCO Financial Reports & Member Statements",
            font=("Helvetica", 15, "bold"),
            bg="#1f3a5f",
            fg="white"
        ).pack(side="left")
        tk.Button(
            header_frame,
            text="Back to Dashboard",
            command=lambda: self.controller.show_frame("DashboardFrame")
        ).pack(side="right")

        # Notebook Tabs
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True, padx=15, pady=10)

        self._build_summary_tab()
        self._build_statement_tab()
        self._build_members_tab()
        self._build_outstanding_loans_tab()
        self._build_repayments_tab()
        self._build_transactions_tab()
        self._build_audit_tab()

    # 1. SACCO Summary Tab
    def _build_summary_tab(self):
        tab = tk.Frame(self.notebook, padx=10, pady=10)
        self.notebook.add(tab, text="SACCO Summary")

        top = tk.Frame(tab)
        top.pack(fill="x", pady=(0, 8))
        tk.Button(
            top, text="Export Summary (.txt)", bg="#1565c0", fg="white",
            command=lambda: self._export_text_widget(self.summary_text, "sacco_summary.txt")
        ).pack(side="right")

        self.summary_text = tk.Text(tab, font=("Courier", 11), state="disabled", bg="#fafafa")
        self.summary_text.pack(fill="both", expand=True)

    # 2. Individual Member Statement Tab
    def _build_statement_tab(self):
        tab = tk.Frame(self.notebook, padx=10, pady=10)
        self.notebook.add(tab, text="Member Statement")

        controls = tk.Frame(tab)
        controls.pack(fill="x", pady=(0, 8))
        tk.Label(controls, text="Select Member:").pack(side="left")
        self.stmt_member_var = tk.StringVar()
        self.stmt_member_cb = ttk.Combobox(
            controls, textvariable=self.stmt_member_var, state="readonly", width=30
        )
        self.stmt_member_cb.pack(side="left", padx=8)
        tk.Button(
            controls, text="Generate Statement", bg="#2e7d32", fg="white",
            command=self.generate_member_statement
        ).pack(side="left", padx=4)
        tk.Button(
            controls, text="Export Statement (.txt)", bg="#1565c0", fg="white",
            command=lambda: self._export_text_widget(self.stmt_text, "member_statement.txt")
        ).pack(side="right")

        self.stmt_text = tk.Text(tab, font=("Courier", 10), state="disabled", bg="#fafafa")
        self.stmt_text.pack(fill="both", expand=True)

    # 3. Members List Report Tab
    def _build_members_tab(self):
        self.members_tree = self._create_table_tab(
            "Members List",
            [
                ("no", "Member No", 85, "center"),
                ("name", "Full Name", 170, "w"),
                ("phone", "Phone", 110, "center"),
                ("email", "Email", 170, "w"),
                ("savings", "Savings (KES)", 120, "e"),
                ("shares", "Shares (KES)", 110, "e"),
                ("loans", "Outstanding Loans", 125, "e"),
            ],
            "sacco_members_report.csv"
        )

    # 4. Outstanding Loans Report Tab
    def _build_outstanding_loans_tab(self):
        self.outstanding_tree = self._create_table_tab(
            "Outstanding Loans",
            [
                ("id", "Loan ID", 65, "center"),
                ("member", "Member", 180, "w"),
                ("date", "Applied Date", 100, "center"),
                ("principal", "Principal (KES)", 115, "e"),
                ("payable", "Total Payable", 115, "e"),
                ("repaid", "Total Repaid", 115, "e"),
                ("balance", "Remaining Bal", 120, "e"),
            ],
            "outstanding_loans_report.csv"
        )

    # 5. Loan Repayments Report Tab
    def _build_repayments_tab(self):
        self.repayments_tree = self._create_table_tab(
            "Loan Repayments",
            [
                ("date", "Date", 135, "center"),
                ("loan_id", "Loan ID", 70, "center"),
                ("member", "Member", 180, "w"),
                ("ref", "Reference", 150, "center"),
                ("amount", "Amount Paid (KES)", 130, "e"),
            ],
            "loan_repayments_report.csv"
        )

    # 6. All Transactions Report Tab
    def _build_transactions_tab(self):
        self.tx_tree = self._create_table_tab(
            "Transaction Report",
            [
                ("date", "Date & Time", 135, "center"),
                ("ref", "Reference", 150, "center"),
                ("member", "Member", 180, "w"),
                ("type", "Type", 125, "center"),
                ("amount", "Amount (KES)", 125, "e"),
            ],
            "transactions_report.csv"
        )

    # 7. Audit Log Tab
    def _build_audit_tab(self):
        self.audit_tree = self._create_table_tab(
            "Audit Log",
            [
                ("time", "Timestamp", 145, "center"),
                ("user", "User", 110, "center"),
                ("action", "Action Performed", 550, "w"),
            ],
            "audit_log_report.csv"
        )

    def _create_table_tab(self, title, col_defs, default_filename):
        tab = tk.Frame(self.notebook, padx=10, pady=10)
        self.notebook.add(tab, text=title)

        top = tk.Frame(tab)
        top.pack(fill="x", pady=(0, 6))

        columns = [c[0] for c in col_defs]
        headers = [c[1] for c in col_defs]

        tree_frame = tk.Frame(tab)
        tree_frame.pack(fill="both", expand=True)

        scroll_y = ttk.Scrollbar(tree_frame, orient="vertical")
        scroll_y.pack(side="right", fill="y")

        tree = ttk.Treeview(tree_frame, columns=columns, show="headings", yscrollcommand=scroll_y.set)
        tree.pack(side="left", fill="both", expand=True)
        scroll_y.config(command=tree.yview)

        for col, label, width, anchor in col_defs:
            tree.heading(col, text=label)
            tree.column(col, width=width, anchor=anchor)

        tk.Button(
            top, text="Export to CSV", bg="#1565c0", fg="white",
            command=lambda: self._export_tree_csv(tree, headers, default_filename)
        ).pack(side="right")

        return tree

    def on_show(self):
        self._load_summary()
        self._load_members_and_dropdown()
        self._load_outstanding_loans()
        self._load_repayments()
        self._load_transactions()
        self._load_audit_logs()

    def _set_text(self, widget, content):
        widget.config(state="normal")
        widget.delete("1.0", tk.END)
        widget.insert("1.0", content)
        widget.config(state="disabled")

    def _load_summary(self):
        stats = services.get_dashboard_summary(self.controller.session)
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        report = (
            "============================================================\n"
            "              YETU SACCO FINANCIAL SUMMARY REPORT           \n"
            "============================================================\n"
            f"Generated On            : {now}\n"
            f"Generated By            : {self.controller.current_user.username}\n"
            "------------------------------------------------------------\n"
            f"Total Active Members    : {stats['total_members']}\n"
            f"Total SACCO Savings     : KES {stats['total_savings']:,.2f}\n"
            f"Total Share Capital     : KES {stats['total_share_capital']:,.2f}\n"
            "------------------------------------------------------------\n"
            f"Total Loans Issued      : KES {stats['total_loans_issued']:,.2f}\n"
            f"Total Loan Repayments   : KES {stats['total_repaid']:,.2f}\n"
            f"Total Outstanding Loans : KES {stats['total_outstanding_loans']:,.2f}\n"
            f"Active Approved Loans   : {stats['approved_loans_count']}\n"
            f"Pending Applications    : {stats['pending_loans_count']}\n"
            "============================================================\n"
        )
        self._set_text(self.summary_text, report)

    def _load_members_and_dropdown(self):
        for item in self.members_tree.get_children():
            self.members_tree.delete(item)
        members = services.get_members(self.controller.session)
        self.member_map = {f"{m.member_no} - {m.full_name}": m.id for m in members}
        self.stmt_member_cb["values"] = list(self.member_map.keys())
        if self.member_map and not self.stmt_member_var.get():
            self.stmt_member_var.set(next(iter(self.member_map)))
            self.generate_member_statement()

        for m in members:
            self.members_tree.insert(
                "", tk.END,
                values=(
                    m.member_no, m.full_name, m.phone, m.email or "",
                    f"{m.total_savings:,.2f}", f"{m.share_capital:,.2f}",
                    f"{m.active_loans_total:,.2f}"
                )
            )

    def generate_member_statement(self):
        member_id = self.member_map.get(self.stmt_member_var.get())
        if member_id is None:
            messagebox.showwarning("Select Member", "Please select a member.")
            return

        data = services.get_member_statement(self.controller.session, member_id)
        m = data["member"]
        lines = [
            "========================================================================",
            "                 YETU SACCO - INDIVIDUAL MEMBER STATEMENT               ",
            "========================================================================",
            f"Member No       : {m.member_no}",
            f"Full Name       : {m.full_name}",
            f"National ID     : {m.national_id}",
            f"Phone / Email   : {m.phone}  |  {m.email or 'N/A'}",
            f"Date Registered : {m.date_joined.strftime('%Y-%m-%d') if m.date_joined else 'N/A'}",
            "------------------------------------------------------------------------",
            f"Savings Balance         : KES {data['total_savings']:,.2f}",
            f"Share Capital           : KES {data['share_capital']:,.2f}",
            f"Outstanding Loan Bal.   : KES {data['outstanding_loans']:,.2f}",
            "------------------------------------------------------------------------",
            "LOAN HISTORY:",
        ]

        if not data["loans"]:
            lines.append("  No loan records found.")
        else:
            lines.append(f"  {'ID':<5}{'Date':<12}{'Principal':>14}{'Payable':>14}{'Remaining':>14}  {'Status'}")
            for l in data["loans"]:
                lines.append(
                    f"  {l.id:<5}{l.application_date.strftime('%Y-%m-%d'):<12}"
                    f"{float(l.principal):>14,.2f}{l.total_payable:>14,.2f}"
                    f"{l.remaining_balance:>14,.2f}  {l.status}"
                )

        lines.append("------------------------------------------------------------------------")
        lines.append("TRANSACTION HISTORY:")
        if not data["transactions"]:
            lines.append("  No transactions recorded.")
        else:
            lines.append(f"  {'Date':<17}{'Type':<16}{'Reference':<22}{'Amount (KES)':>14}")
            for t in data["transactions"]:
                lines.append(
                    f"  {t.date.strftime('%Y-%m-%d %H:%M'):<17}{t.transaction_type:<16}"
                    f"{(t.reference or '-'):<22}{float(t.amount):>14,.2f}"
                )

        lines.append("========================================================================")
        self._set_text(self.stmt_text, "\n".join(lines))

    def _load_outstanding_loans(self):
        for item in self.outstanding_tree.get_children():
            self.outstanding_tree.delete(item)
        loans = services.get_loans(self.controller.session, status="Approved")
        for l in loans:
            member_label = f"{l.member.member_no} - {l.member.full_name}" if l.member else "Unknown"
            self.outstanding_tree.insert(
                "", tk.END,
                values=(
                    l.id, member_label, l.application_date.strftime("%Y-%m-%d"),
                    f"{float(l.principal):,.2f}", f"{l.total_payable:,.2f}",
                    f"{l.total_repaid:,.2f}", f"{l.remaining_balance:,.2f}"
                )
            )

    def _load_repayments(self):
        for item in self.repayments_tree.get_children():
            self.repayments_tree.delete(item)
        repayments = services.get_repayments(self.controller.session)
        for r in repayments:
            member_label = (
                f"{r.loan.member.member_no} - {r.loan.member.full_name}"
                if r.loan and r.loan.member else "Unknown"
            )
            self.repayments_tree.insert(
                "", tk.END,
                values=(
                    r.date.strftime("%Y-%m-%d %H:%M"),
                    r.loan_id,
                    member_label,
                    r.reference or "-",
                    f"{float(r.amount):,.2f}"
                )
            )

    def _load_transactions(self):
        for item in self.tx_tree.get_children():
            self.tx_tree.delete(item)
        txs = services.get_transactions(self.controller.session)
        for t in txs:
            member_label = f"{t.member.member_no} - {t.member.full_name}" if t.member else "Unknown"
            self.tx_tree.insert(
                "", tk.END,
                values=(
                    t.date.strftime("%Y-%m-%d %H:%M"),
                    t.reference or "-",
                    member_label,
                    t.transaction_type,
                    f"{float(t.amount):,.2f}"
                )
            )

    def _load_audit_logs(self):
        for item in self.audit_tree.get_children():
            self.audit_tree.delete(item)
        logs = services.get_audit_logs(self.controller.session)
        for log in logs:
            username = log.user.username if log.user else "System"
            self.audit_tree.insert(
                "", tk.END,
                values=(log.timestamp.strftime("%Y-%m-%d %H:%M:%S"), username, log.action)
            )

    def _export_tree_csv(self, tree, headers, default_name):
        path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            initialfile=default_name,
            filetypes=[("CSV files", "*.csv")]
        )
        if not path:
            return
        rows = [tree.item(item)["values"] for item in tree.get_children()]
        services.export_to_csv(path, headers, rows)
        messagebox.showinfo("Export Complete", f"Report exported to:\n{path}")

    def _export_text_widget(self, text_widget, default_name):
        path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            initialfile=default_name,
            filetypes=[("Text files", "*.txt")]
        )
        if not path:
            return
        content = text_widget.get("1.0", tk.END)
        services.export_to_text(path, content)
        messagebox.showinfo("Export Complete", f"Report exported to:\n{path}")