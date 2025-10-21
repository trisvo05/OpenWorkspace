# -*- coding: utf-8 -*-
import json
import os
import subprocess
import sys
import time
import tkinter as tk
from tkinter import font, messagebox, PanedWindow, Label, Canvas, Frame
import threading
from PIL import Image, ImageTk

# --- PHẦN LOGIC CỐT LÕI (Không thay đổi) ---
CONFIG_FILE = 'workspaces.json'

def load_workspaces():
    """Tải danh sách các workspace từ tệp JSON."""
    try:
        with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        return {"error": f"Không tìm thấy tệp cấu hình '{CONFIG_FILE}'."}
    except json.JSONDecodeError:
        return {"error": f"Tệp '{CONFIG_FILE}' có định dạng JSON không hợp lệ."}

def open_item(item_path):
    """Mở một tệp, thư mục hoặc URL."""
    try:
        if sys.platform == "win32":
            os.startfile(item_path)
        elif sys.platform == "darwin":
            subprocess.run(['open', item_path], check=True)
        else:
            subprocess.run(['xdg-open', item_path], check=True)
        print(f"  ✓ Đã mở: {item_path}")
    except Exception as e:
        print(f"  ✗ Không thể mở '{item_path}': {e}")

def open_app(app_path):
    """Mở một ứng dụng."""
    try:
        if sys.platform == "win32":
            subprocess.Popen([app_path])
        elif sys.platform == "darwin":
            subprocess.Popen(['open', '-a', app_path])
        else:
            subprocess.Popen([app_path])
        print(f"  ✓ Đã khởi chạy: {app_path}")
    except Exception as e:
        print(f"  ✗ Không thể khởi chạy '{app_path}': {e}")

# --- PHẦN GIAO DIỆN ĐỒ HỌA MỚI ---
class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.workspaces = load_workspaces()
        self.current_selection = None
        self._main_logo_photo = None # Tham chiếu cho logo lớn bên phải
        self._list_logo_photos = {} # Tham chiếu cho các logo nhỏ trong danh sách

        # Dùng để quản lý các widget trong danh sách
        self.workspace_list_items = {}
        
        # Cấu hình cửa sổ chính
        self.title("OpenWorkspace - Editor")
        self.geometry("800x600")
        self.minsize(600, 400)
        self.configure(bg="#1e1e1e")

        # Fonts
        self.ui_font = font.Font(family="Segoe UI", size=10)
        self.list_font = font.Font(family="Segoe UI", size=11)
        self.title_font = font.Font(family="Segoe UI", size=14, weight="bold")
        self.editor_font = font.Font(family="Consolas", size=11)

        # Colors
        self.colors = {
            "bg": "#1e1e1e",
            "list_bg": "#252526",
            "list_fg": "#cccccc",
            "list_hover_bg": "#2a2d2e",
            "list_select_bg": "#094771",
            "editor_bg": "#1e1e1e",
            "editor_fg": "#d4d4d4",
            "header_bg": "#333333"
        }

        self.create_widgets()
        self.populate_workspace_list()

    def create_widgets(self):
        paned_window = PanedWindow(self, sashrelief=tk.RAISED, bg=self.colors['bg'], orient=tk.HORIZONTAL)
        paned_window.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # --- Khung bên trái (Danh sách Workspaces) ---
        left_frame = Frame(paned_window, bg=self.colors['list_bg'])
        paned_window.add(left_frame, width=250)

        list_title = Label(left_frame, text="WORKSPACES", font=self.ui_font,
                           fg=self.colors['list_fg'], bg=self.colors['header_bg'], anchor='w', padx=10, pady=5)
        list_title.pack(fill=tk.X)

        # Tạo một canvas có thể cuộn cho danh sách
        list_canvas = Canvas(left_frame, bg=self.colors['list_bg'], highlightthickness=0)
        list_scrollbar = tk.Scrollbar(left_frame, orient="vertical", command=list_canvas.yview)
        self.scrollable_list_frame = Frame(list_canvas, bg=self.colors['list_bg'])

        self.scrollable_list_frame.bind("<Configure>", lambda e: list_canvas.configure(scrollregion=list_canvas.bbox("all")))
        list_canvas.create_window((0, 0), window=self.scrollable_list_frame, anchor="nw")
        list_canvas.configure(yscrollcommand=list_scrollbar.set)
        
        list_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        list_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # --- Khung bên phải (Trình chỉnh sửa JSON) ---
        right_frame = Frame(paned_window, bg=self.colors['bg'])
        paned_window.add(right_frame)

        header_frame = Frame(right_frame, bg=self.colors['bg'])
        header_frame.pack(fill=tk.X, pady=(0, 10))
        self.details_title = Label(header_frame, text="Select a workspace to view/edit", font=self.title_font,
                                   fg=self.colors['list_fg'], bg=self.colors['bg'], anchor='w')
        self.details_title.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self.logo_label = Label(header_frame, bg=self.colors['bg'])
        self.logo_label.pack(side=tk.RIGHT, padx=(10, 0))
        
        button_frame = Frame(right_frame, bg=self.colors['bg'])
        button_frame.pack(fill=tk.X, pady=(0, 10))
        self.run_button = tk.Button(button_frame, text="▶ Run Workspace", font=self.ui_font, bg="#0e639c", fg="white",
                                    relief=tk.FLAT, padx=10, pady=5, state=tk.DISABLED, command=self.run_selected_workspace)
        self.run_button.pack(side=tk.LEFT, padx=(0, 10))
        self.save_button = tk.Button(button_frame, text="💾 Save Changes", font=self.ui_font, bg=self.colors['header_bg'], fg="white",
                                     relief=tk.FLAT, padx=10, pady=5, state=tk.DISABLED, command=self.save_changes)
        self.save_button.pack(side=tk.LEFT)

        editor_frame = Frame(right_frame)
        editor_frame.pack(fill=tk.BOTH, expand=True)
        self.json_editor = tk.Text(editor_frame, font=self.editor_font, bg=self.colors['editor_bg'], fg=self.colors['editor_fg'],
                                   selectbackground="#264f78", insertbackground="white", wrap=tk.WORD, borderwidth=0,
                                   highlightthickness=1, highlightbackground=self.colors['header_bg'])
        self.json_editor.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar = tk.Scrollbar(editor_frame, command=self.json_editor.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.json_editor.config(yscrollcommand=scrollbar.set)
        
    def populate_workspace_list(self):
        """Tạo các mục trong danh sách workspace tùy chỉnh."""
        for widget in self.scrollable_list_frame.winfo_children():
            widget.destroy()
        self.workspace_list_items.clear()
        
        if "error" in self.workspaces:
            error_label = Label(self.scrollable_list_frame, text=self.workspaces["error"], fg="red", bg=self.colors['list_bg'])
            error_label.pack(pady=10)
            return

        for name in sorted(self.workspaces.keys()):
            item_frame = Frame(self.scrollable_list_frame, bg=self.colors['list_bg'], cursor="hand2")
            item_frame.pack(fill=tk.X, padx=2, pady=1)

            # Tải và hiển thị logo nhỏ
            logo_path = self.workspaces[name].get('logo', '')
            logo_label = Label(item_frame, bg=self.colors['list_bg'])
            if logo_path and os.path.exists(logo_path):
                try:
                    img = Image.open(logo_path).resize((24, 24), Image.Resampling.LANCZOS)
                    photo = ImageTk.PhotoImage(img)
                    self._list_logo_photos[name] = photo
                    logo_label.config(image=photo)
                except Exception:
                    logo_label.config(text="■") # Fallback icon
            else:
                 logo_label.config(text="■", fg=self.colors['list_fg'])
            logo_label.pack(side=tk.LEFT, padx=(5, 10), pady=4)

            name_label = Label(item_frame, text=name, font=self.list_font, anchor='w',
                               bg=self.colors['list_bg'], fg=self.colors['list_fg'])
            name_label.pack(side=tk.LEFT, fill=tk.X, expand=True, pady=4)

            # Lưu trữ các thành phần của mục
            self.workspace_list_items[name] = {
                "frame": item_frame,
                "logo": logo_label,
                "name": name_label
            }

            # Gán sự kiện
            for widget in [item_frame, logo_label, name_label]:
                widget.bind("<Button-1>", lambda e, n=name: self.on_workspace_select(n))
                widget.bind("<Enter>", lambda e, n=name: self.on_list_item_hover(n, True))
                widget.bind("<Leave>", lambda e, n=name: self.on_list_item_hover(n, False))

    def on_list_item_hover(self, name, is_hovering):
        """Xử lý khi di chuột qua một mục trong danh sách."""
        if name == self.current_selection: return
        
        item_widgets = self.workspace_list_items.get(name)
        if not item_widgets: return

        new_bg = self.colors['list_hover_bg'] if is_hovering else self.colors['list_bg']
        for key in ["frame", "logo", "name"]:
            item_widgets[key].config(bg=new_bg)

    def on_workspace_select(self, name):
        """Xử lý khi một workspace được chọn."""
        # Bỏ chọn mục hiện tại
        if self.current_selection and self.current_selection in self.workspace_list_items:
            old_item = self.workspace_list_items[self.current_selection]
            for key in ["frame", "logo", "name"]:
                old_item[key].config(bg=self.colors['list_bg'])

        # Chọn mục mới
        self.current_selection = name
        new_item = self.workspace_list_items.get(name)
        if new_item:
            for key in ["frame", "logo", "name"]:
                new_item[key].config(bg=self.colors['list_select_bg'])

        self.update_right_panel()

    def update_right_panel(self):
        """Cập nhật khung bên phải với thông tin của workspace đã chọn."""
        if not self.current_selection: return

        self.details_title.config(text=self.current_selection)

        details = self.workspaces.get(self.current_selection, {})
        pretty_json = json.dumps(details, indent=4, ensure_ascii=False)
        self.json_editor.delete("1.0", tk.END)
        self.json_editor.insert("1.0", pretty_json)

        self.run_button.config(state=tk.NORMAL)
        self.save_button.config(state=tk.NORMAL)

        # Cập nhật logo lớn
        logo_path = details.get('logo', '')
        if logo_path and os.path.exists(logo_path):
            try:
                img = Image.open(logo_path).resize((40, 40), Image.Resampling.LANCZOS)
                photo = ImageTk.PhotoImage(img)
                self._main_logo_photo = photo
                self.logo_label.config(image=photo)
            except Exception as e:
                self.logo_label.config(image='', text="🖼️")
                self._main_logo_photo = None
        else:
            self.logo_label.config(image='', text="")
            self._main_logo_photo = None

    def save_changes(self):
        if not self.current_selection: return
        editor_content = self.json_editor.get("1.0", tk.END).strip()
        try:
            new_details = json.loads(editor_content)
            self.workspaces[self.current_selection] = new_details
            with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
                json.dump(self.workspaces, f, indent=4, ensure_ascii=False)
            messagebox.showinfo("Success", f"Workspace '{self.current_selection}' đã được lưu.")
            self.populate_workspace_list()
            self.on_workspace_select(self.current_selection) # Re-select to update UI
        except json.JSONDecodeError as e:
            messagebox.showerror("Invalid JSON", f"Không thể lưu. Lỗi định dạng JSON:\n\n{e}")
        except Exception as e:
            messagebox.showerror("Error", f"Lỗi không mong muốn khi lưu:\n\n{e}")
            
    def run_selected_workspace(self):
        if not self.current_selection: return
        self.run_button.config(state=tk.DISABLED, text="▶ Running...")
        self.save_button.config(state=tk.DISABLED)
        thread = threading.Thread(target=self.open_workspace_thread, args=(self.current_selection,))
        thread.daemon = True
        thread.start()

    def open_workspace_thread(self, workspace_name):
        print(f"\n🚀 Đang mở workspace '{workspace_name}'...")
        details = self.workspaces.get(workspace_name, {})
        items_to_open = details.get('files', []) + details.get('folders', []) + details.get('urls', [])
        for item in items_to_open:
            open_item(item)
            time.sleep(0.5)
        for app in details.get('apps', []):
            open_app(app)
            time.sleep(1)
        print(f"\n✅ Workspace '{workspace_name}' đã được mở xong!")
        self.run_button.config(state=tk.NORMAL, text="▶ Run Workspace")
        self.save_button.config(state=tk.NORMAL)


if __name__ == "__main__":
    app = App()
    app.mainloop()

