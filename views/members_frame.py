import tkinter as tk
from tkinter import ttk, messagebox
import services


class MembersFrame(tk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent)
        self.controller = controller
        self.selected_member_id = None
        self.selected_member_label = ""

        # Top Header
        header_frame = tk.Frame(self, bg="#1f3a5f", padx=15, pady=10)
        header_frame.pack(fill="x")
        tk.Label(
            header_frame,
            text="Member Registration & Directory",
            font=("Helvetica", 15, "bold"),
            bg="#1f3a5f",
            fg="white"
        ).pack(side="left")
        tk.Button(
            header_frame,
            text="Back to Dashboard",
            command=lambda: self.controller.show_frame("DashboardFrame")
        ).pack(side="right")

        # Main Body
        body = tk.Frame(self, padx=15, pady=10)
        body.pack(fill="both", expand=True)

        # Left Panel: Registration / Edit Form
        form_frame = tk.LabelFrame(body, text="Member Details", padx=12, pady=10, width=300)
        form_frame.pack(side="left", fill="y", padx=(0, 15))
        form_frame.pack_propagate(False)

        tk.Label(form_frame, text="Member ID / No:").pack(anchor="w")
        self.member_no_entry = tk.Entry(form_frame)
        self.member_no_entry.pack(fill="x", pady=(0, 8))

        tk.Label(form_frame, text="Full Name:").pack(anchor="w")
        self.name_entry = tk.Entry(form_frame)
        self.name_entry.pack(fill="x", pady=(0, 8))

        tk.Label(form_frame, text="National ID:").pack(anchor="w")
        self.nat_id_entry = tk.Entry(form_frame)
        self.nat_id_entry.pack(fill="x", pady=(0, 8))

        tk.Label(form_frame, text="Phone Number:").pack(anchor="w")
        self.phone_entry = tk.Entry(form_frame)
        self.phone_entry.pack(fill="x", pady=(0, 8))

        tk.Label(form_frame, text="Email Address:").pack(anchor="w")
        self.email_entry = tk.Entry(form_frame)
        self.email_entry.pack(fill="x", pady=(0, 12))

        tk.Button(
            form_frame, text="Register New Member", bg="#2e7d32", fg="white",
            command=self.handle_register
        ).pack(fill="x", pady=3)
        tk.Button(
            form_frame, text="Update Selected Member", bg="#1565c0", fg="white",
            command=self.handle_update
        ).pack(fill="x", pady=3)
        tk.Button(
            form_frame, text="Remove Selected Member", bg="#c62828", fg="white",
            command=self.handle_remove
        ).pack(fill="x", pady=3)
        tk.Button(
            form_frame, text="Clear / New Form",
            command=self.reset_form
        ).pack(fill="x", pady=(8, 3))

        # Right Panel: Search + Directory Table
        right_frame = tk.Frame(body)
        right_frame.pack(side="right", fill="both", expand=True)

        search_bar = tk.Frame(right_frame)
        search_bar.pack(fill="x", pady=(0, 8))
        tk.Label(search_bar, text="Search (ID, Name, Nat ID, Phone):").pack(side="left")
        self.search_entry = tk.Entry(search_bar)
        self.search_entry.pack(side="left", fill="x", expand=True, padx=8)
        self.search_entry.bind("<Return>", lambda _e: self.refresh_table())
        tk.Button(search_bar, text="Search", command=self.refresh_table).pack(side="left", padx=2)
        tk.Button(search_bar, text="Show All", command=self.clear_search).pack(side="left", padx=2)

        tree_frame = tk.Frame(right_frame)
        tree_frame.pack(fill="both", expand=True)

        scroll_y = ttk.Scrollbar(tree_frame, orient="vertical")
        scroll_y.pack(side="right", fill="y")

        columns = ("no", "name", "nat_id", "phone", "email", "joined", "savings", "loans")
        self.tree = ttk.Treeview(
            tree_frame, columns=columns, show="headings", yscrollcommand=scroll_y.set
        )
        self.tree.pack(side="left", fill="both", expand=True)
        scroll_y.config(command=self.tree.yview)

        headings = {
            "no": ("Member No", 80, "center"),
            "name": ("Full Name", 150, "w"),
            "nat_id": ("National ID", 95, "center"),
            "phone": ("Phone", 100, "center"),
            "email": ("Email", 155, "w"),
            "joined": ("Registered", 85, "center"),
            "savings": ("Savings (KES)", 105, "e"),
            "loans": ("Loan Bal (KES)", 105, "e"),
        }
        for col, (text, width, anchor) in headings.items():
            self.tree.heading(col, text=text)
            self.tree.column(col, width=width, anchor=anchor)

        self.tree.bind("<<TreeviewSelect>>", self.on_row_select)
        self.row_to_member = {}

    def on_show(self):
        self.search_entry.delete(0, tk.END)
        self.reset_form()
        self.refresh_table()

    def clear_search(self):
        self.search_entry.delete(0, tk.END)
        self.refresh_table()

    def reset_form(self):
        self.selected_member_id = None
        self.selected_member_label = ""
        self.member_no_entry.config(state="normal")
        self.member_no_entry.delete(0, tk.END)
        self.member_no_entry.insert(0, services.generate_next_member_no(self.controller.session))
        for entry in (self.name_entry, self.nat_id_entry, self.phone_entry, self.email_entry):
            entry.delete(0, tk.END)

    def refresh_table(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        self.row_to_member.clear()

        members = services.get_members(self.controller.session, self.search_entry.get())
        for m in members:
            joined_str = m.date_joined.strftime("%Y-%m-%d") if m.date_joined else ""
            row_id = self.tree.insert(
                "", tk.END,
                values=(
                    m.member_no,
                    m.full_name,
                    m.national_id,
                    m.phone,
                    m.email or "",
                    joined_str,
                    f"{m.total_savings:,.2f}",
                    f"{m.active_loans_total:,.2f}"
                )
            )
            self.row_to_member[row_id] = m

    def on_row_select(self, _event):
        selection = self.tree.selection()
        if not selection:
            return
        member = self.row_to_member.get(selection[0])
        if not member:
            return

        self.selected_member_id = member.id
        self.selected_member_label = f"{member.member_no} - {member.full_name}"
        self.member_no_entry.config(state="normal")
        self.member_no_entry.delete(0, tk.END)
        self.member_no_entry.insert(0, member.member_no)
        self.member_no_entry.config(state="readonly")

        self.name_entry.delete(0, tk.END)
        self.name_entry.insert(0, member.full_name)
        self.nat_id_entry.delete(0, tk.END)
        self.nat_id_entry.insert(0, member.national_id)
        self.phone_entry.delete(0, tk.END)
        self.phone_entry.insert(0, member.phone)
        self.email_entry.delete(0, tk.END)
        self.email_entry.insert(0, member.email or "")

    def handle_register(self):
        if self.selected_member_id is not None:
            messagebox.showinfo("Info", "Click 'Clear / New Form' before registering a new member.")
            return
        try:
            member = services.register_member(
                self.controller.session,
                self.controller.current_user.id,
                self.member_no_entry.get(),
                self.name_entry.get(),
                self.nat_id_entry.get(),
                self.phone_entry.get(),
                self.email_entry.get()
            )
            messagebox.showinfo(
                "Member Registered",
                f"Member {member.member_no} ({member.full_name}) registered successfully!"
            )
            self.reset_form()
            self.refresh_table()
        except ValueError as exc:
            messagebox.showerror("Validation Error", str(exc))

    def handle_update(self):
        if self.selected_member_id is None:
            messagebox.showwarning("Select Member", "Please select a member from the table to update.")
            return
        try:
            member = services.update_member(
                self.controller.session,
                self.controller.current_user.id,
                self.selected_member_id,
                self.name_entry.get(),
                self.nat_id_entry.get(),
                self.phone_entry.get(),
                self.email_entry.get()
            )
            messagebox.showinfo("Updated", f"Member {member.member_no} updated successfully.")
            self.reset_form()
            self.refresh_table()
        except ValueError as exc:
            messagebox.showerror("Update Error", str(exc))

    def handle_remove(self):
        if not self.controller.current_user.has_permission("MEMBER_DELETE"):
            messagebox.showerror("Access Denied", "Only System Administrators can remove members.")
            return
        if self.selected_member_id is None:
            messagebox.showwarning("Select Member", "Please select a member to remove.")
            return
        confirm = messagebox.askyesno(
            "Confirm Removal",
            f"Are you sure you want to remove {self.selected_member_label} from active SACCO records?"
        )
        if not confirm:
            return
        try:
            member = services.remove_member(
                self.controller.session,
                self.controller.current_user.id,
                self.selected_member_id
            )
            messagebox.showinfo("Removed", f"Member {member.member_no} has been removed.")
            self.reset_form()
            self.refresh_table()
        except ValueError as exc:
            messagebox.showerror("Removal Denied", str(exc))