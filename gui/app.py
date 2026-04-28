import tkinter as tk
from tkinter import ttk, messagebox, Toplevel
from typing import Optional, Dict, Any, List
import io
from PIL import Image, ImageTk
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from gui.data_manager import DataManager, HistoryManager, User
from gui.model_manager import get_model_manager, ModelInfo
from gui.plot_manager import get_plot_manager

class LoginWindow:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("GGanalysis 抽卡分析系统 - 登录")
        self.root.geometry("400x300")
        self.root.resizable(False, False)
        
        self.data_manager = DataManager()
        self.current_user: Optional[User] = None
        
        self._create_widgets()
    
    def _create_widgets(self):
        main_frame = ttk.Frame(self.root, padding="40")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        title_label = ttk.Label(main_frame, text="GGanalysis 抽卡分析系统", font=("Arial", 16, "bold"))
        title_label.pack(pady=(0, 30))
        
        username_frame = ttk.Frame(main_frame)
        username_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(username_frame, text="用户名:", font=("Arial", 11)).pack(side=tk.LEFT)
        self.username_entry = ttk.Entry(username_frame, font=("Arial", 11), width=20)
        self.username_entry.pack(side=tk.RIGHT, padx=(10, 0))
        self.username_entry.focus()
        
        password_frame = ttk.Frame(main_frame)
        password_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(password_frame, text="密码:", font=("Arial", 11)).pack(side=tk.LEFT)
        self.password_entry = ttk.Entry(password_frame, font=("Arial", 11), width=20, show="*")
        self.password_entry.pack(side=tk.RIGHT, padx=(10, 0))
        self.password_entry.bind("<Return>", lambda e: self._do_login())
        
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill=tk.X, pady=(30, 0))
        
        login_btn = ttk.Button(button_frame, text="登录", command=self._do_login, width=15)
        login_btn.pack(side=tk.LEFT, padx=(0, 10))
        
        exit_btn = ttk.Button(button_frame, text="退出", command=self.root.quit, width=15)
        exit_btn.pack(side=tk.RIGHT)
        
        info_frame = ttk.Frame(main_frame)
        info_frame.pack(fill=tk.X, pady=(20, 0))
        
        info_label = ttk.Label(info_frame, text="测试账号:\n管理员: admin / admin123\n普通用户: user1 / user123", 
                               font=("Arial", 9), foreground="gray", justify=tk.LEFT)
        info_label.pack(anchor=tk.W)
    
    def _do_login(self):
        username = self.username_entry.get().strip()
        password = self.password_entry.get()
        
        if not username or not password:
            messagebox.showerror("错误", "请输入用户名和密码！")
            return
        
        user = self.data_manager.validate_user(username, password)
        
        if user:
            self.current_user = user
            messagebox.showinfo("登录成功", f"欢迎回来，{user.username}！\n您的角色: {'管理员' if user.role == 'admin' else '普通用户'}")
            self._open_main_window()
        else:
            messagebox.showerror("登录失败", "用户名或密码错误！")
    
    def _open_main_window(self):
        self.root.withdraw()
        main_window = MainWindow(self.root, self.current_user, self.data_manager)

class MainWindow:
    def __init__(self, parent: tk.Tk, user: User, data_manager: DataManager):
        self.parent = parent
        self.user = user
        self.data_manager = data_manager
        self.history_manager = HistoryManager(user.username)
        self.model_manager = get_model_manager()
        self.plot_manager = get_plot_manager()
        
        self.root = Toplevel(parent)
        self.root.title(f"GGanalysis 抽卡分析系统 - {user.username} ({'管理员' if user.role == 'admin' else '普通用户'})")
        self.root.geometry("1200x800")
        self.root.minsize(1000, 700)
        
        self.current_model: Optional[ModelInfo] = None
        self.current_result = None
        self.comparison_models: List[ModelInfo] = []
        self.comparison_params: List[Dict[str, Any]] = []
        
        self._create_menu()
        self._create_notebook()
        
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        
        self._load_models()
    
    def _create_menu(self):
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)
        
        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="文件", menu=file_menu)
        file_menu.add_command(label="返回登录", command=self._back_to_login)
        file_menu.add_separator()
        file_menu.add_command(label="退出", command=self._on_close)
        
        if self.user.role == 'admin':
            admin_menu = tk.Menu(menubar, tearoff=0)
            menubar.add_cascade(label="管理", menu=admin_menu)
            admin_menu.add_command(label="账号管理", command=self._show_user_management)
        
        help_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="帮助", menu=help_menu)
        help_menu.add_command(label="关于", command=self._show_about)
    
    def _create_notebook(self):
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        self.analysis_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.analysis_frame, text="  抽卡分析  ")
        self._create_analysis_tab()
        
        self.history_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.history_frame, text="  历史记录  ")
        self._create_history_tab()
        
        self.comparison_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.comparison_frame, text="  多模型对比  ")
        self._create_comparison_tab()
        
        if self.user.role == 'admin':
            self.user_management_frame = ttk.Frame(self.notebook)
            self.notebook.add(self.user_management_frame, text="  账号管理  ")
            self._create_user_management_tab()
    
    def _create_analysis_tab(self):
        left_pane = ttk.Frame(self.analysis_frame, width=350)
        left_pane.pack(side=tk.LEFT, fill=tk.Y, padx=5, pady=5)
        left_pane.pack_propagate(False)
        
        right_pane = ttk.Frame(self.analysis_frame)
        right_pane.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        game_label = ttk.Label(left_pane, text="选择游戏:", font=("Arial", 11, "bold"))
        game_label.pack(anchor=tk.W, pady=(0, 5))
        
        self.game_combobox = ttk.Combobox(left_pane, state="readonly", font=("Arial", 10), width=30)
        self.game_combobox.pack(fill=tk.X, pady=(0, 15))
        self.game_combobox.bind("<<ComboboxSelected>>", self._on_game_selected)
        
        model_label = ttk.Label(left_pane, text="选择模型:", font=("Arial", 11, "bold"))
        model_label.pack(anchor=tk.W, pady=(0, 5))
        
        self.model_combobox = ttk.Combobox(left_pane, state="readonly", font=("Arial", 10), width=30)
        self.model_combobox.pack(fill=tk.X, pady=(0, 15))
        self.model_combobox.bind("<<ComboboxSelected>>", self._on_model_selected)
        
        params_label = ttk.Label(left_pane, text="参数设置:", font=("Arial", 11, "bold"))
        params_label.pack(anchor=tk.W, pady=(0, 5))
        
        params_container = ttk.Frame(left_pane)
        params_container.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        
        self.params_canvas = tk.Canvas(params_container, highlightthickness=0)
        self.params_scrollbar = ttk.Scrollbar(params_container, orient="vertical", command=self.params_canvas.yview)
        self.params_inner_frame = ttk.Frame(self.params_canvas)
        
        self.params_inner_frame.bind(
            "<Configure>",
            lambda e: self.params_canvas.configure(scrollregion=self.params_canvas.bbox("all"))
        )
        
        self.params_canvas.create_window((0, 0), window=self.params_inner_frame, anchor="nw", width=320)
        self.params_canvas.configure(yscrollcommand=self.params_scrollbar.set)
        
        self.params_canvas.pack(side="left", fill="both", expand=True)
        self.params_scrollbar.pack(side="right", fill="y")
        
        self.param_entries: Dict[str, ttk.Entry] = {}
        
        button_frame = ttk.Frame(left_pane)
        button_frame.pack(fill=tk.X, pady=(10, 0))
        
        self.calculate_btn = ttk.Button(button_frame, text="计算", command=self._do_calculate, width=15)
        self.calculate_btn.pack(side=tk.LEFT, padx=(0, 5))
        
        self.save_history_btn = ttk.Button(button_frame, text="保存记录", command=self._save_to_history, width=15, state=tk.DISABLED)
        self.save_history_btn.pack(side=tk.RIGHT)
        
        self._create_result_area(right_pane)
    
    def _create_result_area(self, parent):
        result_notebook = ttk.Notebook(parent)
        result_notebook.pack(fill=tk.BOTH, expand=True)
        
        stats_frame = ttk.Frame(result_notebook)
        result_notebook.add(stats_frame, text="  统计结果  ")
        
        self.stats_text = tk.Text(stats_frame, font=("Consolas", 11), wrap=tk.WORD, state=tk.DISABLED)
        self.stats_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        dist_frame = ttk.Frame(result_notebook)
        result_notebook.add(dist_frame, text="  概率分布图  ")
        
        self.dist_canvas = tk.Canvas(dist_frame, bg='white')
        self.dist_canvas.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        cdf_frame = ttk.Frame(result_notebook)
        result_notebook.add(cdf_frame, text="  累积分布图  ")
        
        self.cdf_canvas = tk.Canvas(cdf_frame, bg='white')
        self.cdf_canvas.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
    
    def _create_history_tab(self):
        top_frame = ttk.Frame(self.history_frame)
        top_frame.pack(fill=tk.X, padx=5, pady=5)
        
        refresh_btn = ttk.Button(top_frame, text="刷新", command=self._refresh_history)
        refresh_btn.pack(side=tk.RIGHT, padx=5)
        
        delete_btn = ttk.Button(top_frame, text="删除选中", command=self._delete_selected_history)
        delete_btn.pack(side=tk.RIGHT, padx=5)
        
        load_btn = ttk.Button(top_frame, text="加载选中记录", command=self._load_selected_history)
        load_btn.pack(side=tk.RIGHT, padx=5)
        
        columns = ("record_id", "timestamp", "game", "model_name", "params_preview")
        self.history_tree = ttk.Treeview(self.history_frame, columns=columns, show="headings", selectmode="extended")
        
        self.history_tree.heading("record_id", text="ID")
        self.history_tree.heading("timestamp", text="时间")
        self.history_tree.heading("game", text="游戏")
        self.history_tree.heading("model_name", text="模型")
        self.history_tree.heading("params_preview", text="参数预览")
        
        self.history_tree.column("record_id", width=50)
        self.history_tree.column("timestamp", width=150)
        self.history_tree.column("game", width=100)
        self.history_tree.column("model_name", width=150)
        self.history_tree.column("params_preview", width=300)
        
        scrollbar_y = ttk.Scrollbar(self.history_frame, orient=tk.VERTICAL, command=self.history_tree.yview)
        scrollbar_x = ttk.Scrollbar(self.history_frame, orient=tk.HORIZONTAL, command=self.history_tree.xview)
        self.history_tree.configure(yscrollcommand=scrollbar_y.set, xscrollcommand=scrollbar_x.set)
        
        self.history_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar_y.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.history_tree.bind("<Double-1>", lambda e: self._load_selected_history())
        
        self._refresh_history()
    
    def _create_comparison_tab(self):
        left_frame = ttk.Frame(self.comparison_frame, width=400)
        left_frame.pack(side=tk.LEFT, fill=tk.Y, padx=5, pady=5)
        left_frame.pack_propagate(False)
        
        right_frame = ttk.Frame(self.comparison_frame)
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        add_label = ttk.Label(left_frame, text="添加模型到对比列表:", font=("Arial", 11, "bold"))
        add_label.pack(anchor=tk.W, pady=(0, 5))
        
        add_game_label = ttk.Label(left_frame, text="游戏:")
        add_game_label.pack(anchor=tk.W)
        
        self.comp_game_combobox = ttk.Combobox(left_frame, state="readonly", font=("Arial", 10), width=40)
        self.comp_game_combobox.pack(fill=tk.X, pady=(0, 10))
        self.comp_game_combobox.bind("<<ComboboxSelected>>", self._on_comp_game_selected)
        
        add_model_label = ttk.Label(left_frame, text="模型:")
        add_model_label.pack(anchor=tk.W)
        
        self.comp_model_combobox = ttk.Combobox(left_frame, state="readonly", font=("Arial", 10), width=40)
        self.comp_model_combobox.pack(fill=tk.X, pady=(0, 10))
        self.comp_model_combobox.bind("<<ComboboxSelected>>", self._on_comp_model_selected)
        
        comp_params_label = ttk.Label(left_frame, text="参数设置:", font=("Arial", 10, "bold"))
        comp_params_label.pack(anchor=tk.W, pady=(0, 5))
        
        comp_params_container = ttk.Frame(left_frame)
        comp_params_container.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        
        self.comp_params_canvas = tk.Canvas(comp_params_container, highlightthickness=0)
        self.comp_params_scrollbar = ttk.Scrollbar(comp_params_container, orient="vertical", command=self.comp_params_canvas.yview)
        self.comp_params_inner_frame = ttk.Frame(self.comp_params_canvas)
        
        self.comp_params_inner_frame.bind(
            "<Configure>",
            lambda e: self.comp_params_canvas.configure(scrollregion=self.comp_params_canvas.bbox("all"))
        )
        
        self.comp_params_canvas.create_window((0, 0), window=self.comp_params_inner_frame, anchor="nw", width=370)
        self.comp_params_canvas.configure(yscrollcommand=self.comp_params_scrollbar.set)
        
        self.comp_params_canvas.pack(side="left", fill="both", expand=True)
        self.comp_params_scrollbar.pack(side="right", fill="y")
        
        self.comp_param_entries: Dict[str, ttk.Entry] = {}
        
        add_btn_frame = ttk.Frame(left_frame)
        add_btn_frame.pack(fill=tk.X, pady=(10, 0))
        
        add_model_btn = ttk.Button(add_btn_frame, text="添加到对比", command=self._add_to_comparison)
        add_model_btn.pack(side=tk.LEFT, padx=(0, 5))
        
        clear_list_btn = ttk.Button(add_btn_frame, text="清空列表", command=self._clear_comparison_list)
        clear_list_btn.pack(side=tk.RIGHT)
        
        list_label = ttk.Label(left_frame, text="\n已添加的模型:", font=("Arial", 11, "bold"))
        list_label.pack(anchor=tk.W, pady=(10, 5))
        
        list_frame = ttk.Frame(left_frame)
        list_frame.pack(fill=tk.BOTH, expand=True)
        
        columns = ("game", "model", "params")
        self.comparison_tree = ttk.Treeview(list_frame, columns=columns, show="headings", height=5)
        
        self.comparison_tree.heading("game", text="游戏")
        self.comparison_tree.heading("model", text="模型")
        self.comparison_tree.heading("params", text="参数")
        
        self.comparison_tree.column("game", width=80)
        self.comparison_tree.column("model", width=120)
        self.comparison_tree.column("params", width=150)
        
        comp_scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.comparison_tree.yview)
        self.comparison_tree.configure(yscrollcommand=comp_scrollbar.set)
        
        self.comparison_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        comp_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        do_compare_btn = ttk.Button(left_frame, text="执行对比", command=self._do_comparison)
        do_compare_btn.pack(fill=tk.X, pady=(10, 0))
        
        comp_result_notebook = ttk.Notebook(right_frame)
        comp_result_notebook.pack(fill=tk.BOTH, expand=True)
        
        comp_stats_frame = ttk.Frame(comp_result_notebook)
        comp_result_notebook.add(comp_stats_frame, text="  对比统计  ")
        
        self.comp_stats_text = tk.Text(comp_stats_frame, font=("Consolas", 11), wrap=tk.WORD, state=tk.DISABLED)
        self.comp_stats_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        comp_dist_frame = ttk.Frame(comp_result_notebook)
        comp_result_notebook.add(comp_dist_frame, text="  概率分布对比图  ")
        
        self.comp_dist_canvas = tk.Canvas(comp_dist_frame, bg='white')
        self.comp_dist_canvas.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        comp_cdf_frame = ttk.Frame(comp_result_notebook)
        comp_result_notebook.add(comp_cdf_frame, text="  累积分布对比图  ")
        
        self.comp_cdf_canvas = tk.Canvas(comp_cdf_frame, bg='white')
        self.comp_cdf_canvas.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
    
    def _create_user_management_tab(self):
        top_frame = ttk.Frame(self.user_management_frame)
        top_frame.pack(fill=tk.X, padx=5, pady=5)
        
        add_btn = ttk.Button(top_frame, text="新增账号", command=self._show_add_user_dialog)
        add_btn.pack(side=tk.LEFT, padx=5)
        
        refresh_btn = ttk.Button(top_frame, text="刷新", command=self._refresh_user_list)
        refresh_btn.pack(side=tk.LEFT, padx=5)
        
        columns = ("username", "password", "role")
        self.user_tree = ttk.Treeview(self.user_management_frame, columns=columns, show="headings", selectmode="browse")
        
        self.user_tree.heading("username", text="用户名")
        self.user_tree.heading("password", text="密码")
        self.user_tree.heading("role", text="角色")
        
        self.user_tree.column("username", width=200)
        self.user_tree.column("password", width=150)
        self.user_tree.column("role", width=100)
        
        scrollbar = ttk.Scrollbar(self.user_management_frame, orient=tk.VERTICAL, command=self.user_tree.yview)
        self.user_tree.configure(yscrollcommand=scrollbar.set)
        
        self.user_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5, pady=5)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        btn_frame = ttk.Frame(self.user_management_frame)
        btn_frame.pack(side=tk.RIGHT, fill=tk.Y, padx=5, pady=5)
        
        edit_pwd_btn = ttk.Button(btn_frame, text="修改密码", command=self._show_edit_password_dialog, width=15)
        edit_pwd_btn.pack(pady=5)
        
        reset_pwd_btn = ttk.Button(btn_frame, text="重置密码", command=self._reset_user_password, width=15)
        reset_pwd_btn.pack(pady=5)
        
        delete_btn = ttk.Button(btn_frame, text="删除账号", command=self._delete_user, width=15)
        delete_btn.pack(pady=5)
        
        self._refresh_user_list()
    
    def _load_models(self):
        games = self.model_manager.get_game_list()
        game_names = [name for _, name in games]
        game_modules = [module for module, _ in games]
        
        self.game_map = {name: module for module, name in games}
        
        self.game_combobox['values'] = game_names
        self.comp_game_combobox['values'] = game_names
        
        if game_names:
            self.game_combobox.current(0)
            self.comp_game_combobox.current(0)
            self._on_game_selected(None)
            self._on_comp_game_selected(None)
    
    def _on_game_selected(self, event):
        game_name = self.game_combobox.get()
        game_module = self.game_map.get(game_name)
        
        if game_module:
            models = self.model_manager.get_models_for_game(game_module)
            model_display_names = [m.display_name for m in models]
            
            self.model_map = {m.display_name: m for m in models}
            self.model_combobox['values'] = model_display_names
            
            if model_display_names:
                self.model_combobox.current(0)
                self._on_model_selected(None)
    
    def _on_model_selected(self, event):
        model_name = self.model_combobox.get()
        self.current_model = self.model_map.get(model_name)
        
        for widget in self.params_inner_frame.winfo_children():
            widget.destroy()
        self.param_entries.clear()
        
        if self.current_model:
            for param in self.current_model.parameters:
                if param['name'] == 'multi_dist':
                    continue
                
                param_frame = ttk.Frame(self.params_inner_frame)
                param_frame.pack(fill=tk.X, pady=2, padx=5)
                
                label_text = param.get('display_name', param['name'])
                ttk.Label(param_frame, text=f"{label_text}:", width=15).pack(side=tk.LEFT)
                
                default_value = param.get('default', 0)
                if param.get('type') == bool:
                    var = tk.BooleanVar(value=default_value)
                    entry = ttk.Checkbutton(param_frame, variable=var)
                    entry.var = var
                else:
                    entry = ttk.Entry(param_frame, width=15)
                    entry.insert(0, str(default_value))
                
                entry.pack(side=tk.RIGHT)
                self.param_entries[param['name']] = entry
    
    def _on_comp_game_selected(self, event):
        game_name = self.comp_game_combobox.get()
        game_module = self.game_map.get(game_name)
        
        if game_module:
            models = self.model_manager.get_models_for_game(game_module)
            model_display_names = [m.display_name for m in models]
            
            self.comp_model_map = {m.display_name: m for m in models}
            self.comp_model_combobox['values'] = model_display_names
            
            if model_display_names:
                self.comp_model_combobox.current(0)
                self._on_comp_model_selected(None)
    
    def _on_comp_model_selected(self, event):
        model_name = self.comp_model_combobox.get()
        model = self.comp_model_map.get(model_name)
        
        for widget in self.comp_params_inner_frame.winfo_children():
            widget.destroy()
        self.comp_param_entries.clear()
        
        if model:
            for param in model.parameters:
                if param['name'] == 'multi_dist':
                    continue
                
                param_frame = ttk.Frame(self.comp_params_inner_frame)
                param_frame.pack(fill=tk.X, pady=2, padx=5)
                
                label_text = param.get('display_name', param['name'])
                ttk.Label(param_frame, text=f"{label_text}:", width=18).pack(side=tk.LEFT)
                
                default_value = param.get('default', 0)
                if param.get('type') == bool:
                    var = tk.BooleanVar(value=default_value)
                    entry = ttk.Checkbutton(param_frame, variable=var)
                    entry.var = var
                else:
                    entry = ttk.Entry(param_frame, width=15)
                    entry.insert(0, str(default_value))
                
                entry.pack(side=tk.RIGHT)
                self.comp_param_entries[param['name']] = entry
    
    def _do_calculate(self):
        if not self.current_model:
            messagebox.showwarning("警告", "请先选择模型！")
            return
        
        params = {}
        for param_name, entry in self.param_entries.items():
            param_info = next((p for p in self.current_model.parameters if p['name'] == param_name), None)
            if param_info:
                if param_info.get('type') == bool:
                    params[param_name] = entry.var.get()
                else:
                    try:
                        value = int(entry.get())
                        params[param_name] = value
                    except ValueError:
                        messagebox.showerror("错误", f"参数 {param_name} 必须是整数！")
                        return
        
        params['multi_dist'] = False
        
        try:
            self.current_result = self.current_model.calculate(**params)
            
            self._display_result(self.current_result, self.current_model)
            self.save_history_btn.config(state=tk.NORMAL)
            
            self.last_calculation = {
                'game_module': self.game_map.get(self.game_combobox.get()),
                'game_name': self.game_combobox.get(),
                'model': self.current_model,
                'params': params
            }
            
        except Exception as e:
            messagebox.showerror("计算错误", f"计算过程中发生错误:\n{str(e)}")
            import traceback
            traceback.print_exc()
    
    def _display_result(self, dist, model: ModelInfo):
        self.stats_text.config(state=tk.NORMAL)
        self.stats_text.delete(1.0, tk.END)
        
        stats_info = f"{'='*60}\n"
        stats_info += f"游戏: {model.game_name}\n"
        stats_info += f"模型: {model.display_name}\n"
        stats_info += f"{'='*60}\n\n"
        
        if not hasattr(dist, 'exp') or not hasattr(dist, 'var'):
            pass
        elif not (hasattr(dist, 'p_sum') and abs(dist.p_sum - 1) > 0.001):
            exp = dist.exp
            var = dist.var
            std = var ** 0.5
            cdf = dist.cdf
            
            stats_info += f"【统计信息】\n"
            stats_info += f"  期望抽数: {exp:.4f}\n"
            stats_info += f"  方差: {var:.4f}\n"
            stats_info += f"  标准差: {std:.4f}\n\n"
            
            quantiles = [0.1, 0.25, 0.5, 0.75, 0.9, 0.99]
            stats_info += f"【分位点信息】\n"
            for q in quantiles:
                pos = dist.quantile_point(q)
                stats_info += f"  {int(q*100):>3}% 概率在 {pos:>4} 抽内获得\n"
            
            stats_info += f"\n【分布信息】\n"
            stats_info += f"  分布长度: {len(dist)} 抽\n"
            
            if len(dist) > 1:
                peak_pos = dist.dist.argmax()
                peak_prob = dist.dist[peak_pos]
                stats_info += f"  峰值位置: 第 {peak_pos} 抽 (概率: {peak_prob:.6f})\n"
        
        self.stats_text.insert(tk.END, stats_info)
        self.stats_text.config(state=tk.DISABLED)
        
        try:
            dist_buf = self.plot_manager.plot_distribution(
                dist, 
                title=f"{model.display_name} - 概率分布",
                item_name="道具",
                plot_type='pmf'
            )
            self._display_image(dist_buf, self.dist_canvas)
        except Exception as e:
            print(f"Error plotting PMF: {e}")
        
        try:
            cdf_buf = self.plot_manager.plot_distribution(
                dist,
                title=f"{model.display_name} - 累积分布",
                item_name="道具",
                plot_type='cdf'
            )
            self._display_image(cdf_buf, self.cdf_canvas)
        except Exception as e:
            print(f"Error plotting CDF: {e}")
    
    def _display_image(self, buf: io.BytesIO, canvas: tk.Canvas):
        try:
            img = Image.open(buf)
            
            canvas.update()
            canvas_width = canvas.winfo_width()
            canvas_height = canvas.winfo_height()
            
            if canvas_width < 100:
                canvas_width = 800
            if canvas_height < 100:
                canvas_height = 600
            
            img_ratio = img.width / img.height
            canvas_ratio = canvas_width / canvas_height
            
            if img_ratio > canvas_ratio:
                new_width = canvas_width - 20
                new_height = int(new_width / img_ratio)
            else:
                new_height = canvas_height - 20
                new_width = int(new_height * img_ratio)
            
            img = img.resize((new_width, new_height), Image.Resampling.LANCZOS)
            
            canvas.image = ImageTk.PhotoImage(img)
            canvas.delete("all")
            canvas.create_image(canvas_width // 2, canvas_height // 2, image=canvas.image, anchor=tk.CENTER)
            
        except Exception as e:
            print(f"Error displaying image: {e}")
            import traceback
            traceback.print_exc()
    
    def _save_to_history(self):
        if not hasattr(self, 'last_calculation') or not self.current_result:
            messagebox.showwarning("警告", "没有可保存的计算结果！")
            return
        
        calc = self.last_calculation
        
        result_data = {
            'exp': float(self.current_result.exp) if hasattr(self.current_result, 'exp') else None,
            'var': float(self.current_result.var) if hasattr(self.current_result, 'var') else None,
            'dist_len': len(self.current_result),
        }
        
        try:
            record_id = self.history_manager.add_record(
                game=calc['game_name'],
                model=calc['model'].name,
                model_name=calc['model'].display_name,
                parameters=calc['params'],
                result=result_data
            )
            messagebox.showinfo("成功", f"历史记录已保存！(记录ID: {record_id})")
            self._refresh_history()
        except Exception as e:
            messagebox.showerror("错误", f"保存历史记录失败:\n{str(e)}")
    
    def _refresh_history(self):
        for item in self.history_tree.get_children():
            self.history_tree.delete(item)
        
        try:
            records = self.history_manager.get_all_history()
            for record in reversed(records):
                params_preview = ', '.join([f"{k}={v}" for k, v in record.parameters.items()])
                if len(params_preview) > 40:
                    params_preview = params_preview[:40] + "..."
                
                self.history_tree.insert("", tk.END, values=(
                    record.record_id,
                    record.timestamp,
                    record.game,
                    record.model_name,
                    params_preview
                ), tags=(record.record_id,))
        except Exception as e:
            print(f"Error refreshing history: {e}")
    
    def _load_selected_history(self):
        selected_items = self.history_tree.selection()
        if not selected_items:
            messagebox.showwarning("警告", "请先选择一条历史记录！")
            return
        
        if len(selected_items) > 1:
            messagebox.showwarning("警告", "一次只能加载一条记录！")
            return
        
        item = selected_items[0]
        values = self.history_tree.item(item, 'values')
        record_id = int(values[0])
        
        records = self.history_manager.get_all_history()
        record = next((r for r in records if r.record_id == record_id), None)
        
        if not record:
            messagebox.showerror("错误", "找不到该记录！")
            return
        
        try:
            game_name = record.game
            if game_name in self.game_map:
                self.game_combobox.set(game_name)
                self._on_game_selected(None)
                
                model_info = self.model_manager.get_model(self.game_map[game_name], record.model)
                if model_info and model_info.display_name in self.model_map:
                    self.model_combobox.set(model_info.display_name)
                    self._on_model_selected(None)
                    
                    for param_name, param_value in record.parameters.items():
                        if param_name in self.param_entries:
                            entry = self.param_entries[param_name]
                            if hasattr(entry, 'var'):
                                entry.var.set(param_value)
                            else:
                                entry.delete(0, tk.END)
                                entry.insert(0, str(param_value))
                    
                    self._do_calculate()
                    
                    messagebox.showinfo("成功", f"已加载记录: {record.model_name}")
                    self.notebook.select(self.analysis_frame)
        except Exception as e:
            messagebox.showerror("错误", f"加载记录失败:\n{str(e)}")
            import traceback
            traceback.print_exc()
    
    def _delete_selected_history(self):
        selected_items = self.history_tree.selection()
        if not selected_items:
            messagebox.showwarning("警告", "请先选择要删除的记录！")
            return
        
        if not messagebox.askyesno("确认", f"确定要删除选中的 {len(selected_items)} 条记录吗？"):
            return
        
        for item in selected_items:
            values = self.history_tree.item(item, 'values')
            record_id = int(values[0])
            self.history_manager.delete_record(record_id)
        
        self._refresh_history()
        messagebox.showinfo("成功", "记录已删除！")
    
    def _add_to_comparison(self):
        game_name = self.comp_game_combobox.get()
        model_name = self.comp_model_combobox.get()
        
        if not game_name or not model_name:
            messagebox.showwarning("警告", "请先选择游戏和模型！")
            return
        
        model = self.comp_model_map.get(model_name)
        if not model:
            return
        
        params = {}
        for param_name, entry in self.comp_param_entries.items():
            param_info = next((p for p in model.parameters if p['name'] == param_name), None)
            if param_info:
                if param_info.get('type') == bool:
                    params[param_name] = entry.var.get()
                else:
                    try:
                        value = int(entry.get())
                        params[param_name] = value
                    except ValueError:
                        messagebox.showerror("错误", f"参数 {param_name} 必须是整数！")
                        return
        
        params['multi_dist'] = False
        
        self.comparison_models.append(model)
        self.comparison_params.append(params)
        
        params_preview = ', '.join([f"{k}={v}" for k, v in params.items() if k != 'multi_dist'])
        self.comparison_tree.insert("", tk.END, values=(
            game_name,
            model.display_name,
            params_preview
        ))
        
        messagebox.showinfo("成功", f"已添加模型: {model.display_name}")
    
    def _clear_comparison_list(self):
        self.comparison_models.clear()
        self.comparison_params.clear()
        for item in self.comparison_tree.get_children():
            self.comparison_tree.delete(item)
    
    def _do_comparison(self):
        if len(self.comparison_models) < 2:
            messagebox.showwarning("警告", "请至少添加2个模型进行对比！")
            return
        
        try:
            distributions = []
            labels = []
            
            for i, (model, params) in enumerate(zip(self.comparison_models, self.comparison_params)):
                dist = model.calculate(**params)
                distributions.append(dist)
                labels.append(f"{model.game_name} - {model.display_name}")
            
            self.comp_stats_text.config(state=tk.NORMAL)
            self.comp_stats_text.delete(1.0, tk.END)
            
            stats_info = f"{'='*70}\n"
            stats_info += f"多模型对比统计\n"
            stats_info += f"{'='*70}\n\n"
            
            for i, (dist, label) in enumerate(zip(distributions, labels)):
                stats_info += f"【模型 {i+1}: {label}】\n"
                if hasattr(dist, 'exp') and hasattr(dist, 'var'):
                    stats_info += f"  期望抽数: {dist.exp:.4f}\n"
                    stats_info += f"  标准差: {dist.var**0.5:.4f}\n"
                    
                    quantiles = [0.1, 0.25, 0.5, 0.75, 0.9, 0.99]
                    q_str = ", ".join([f"{int(q*100)}%={dist.quantile_point(q)}" for q in quantiles])
                    stats_info += f"  分位点: {q_str}\n"
                stats_info += "\n"
            
            self.comp_stats_text.insert(tk.END, stats_info)
            self.comp_stats_text.config(state=tk.DISABLED)
            
            dist_buf = self.plot_manager.plot_comparison(
                distributions,
                labels,
                title="多模型概率分布对比",
                plot_type='pmf'
            )
            self._display_image(dist_buf, self.comp_dist_canvas)
            
            cdf_buf = self.plot_manager.plot_comparison(
                distributions,
                labels,
                title="多模型累积分布对比",
                plot_type='cdf'
            )
            self._display_image(cdf_buf, self.comp_cdf_canvas)
            
            messagebox.showinfo("成功", "对比计算完成！")
            
        except Exception as e:
            messagebox.showerror("错误", f"对比计算失败:\n{str(e)}")
            import traceback
            traceback.print_exc()
    
    def _refresh_user_list(self):
        for item in self.user_tree.get_children():
            self.user_tree.delete(item)
        
        df = self.data_manager.get_all_users()
        for _, row in df.iterrows():
            self.user_tree.insert("", tk.END, values=(
                row['username'],
                row['password'],
                '管理员' if row['role'] == 'admin' else '普通用户'
            ))
    
    def _show_add_user_dialog(self):
        dialog = Toplevel(self.root)
        dialog.title("新增账号")
        dialog.geometry("350x200")
        dialog.resizable(False, False)
        dialog.transient(self.root)
        dialog.grab_set()
        
        frame = ttk.Frame(dialog, padding=20)
        frame.pack(fill=tk.BOTH, expand=True)
        
        ttk.Label(frame, text="用户名:", font=("Arial", 10)).grid(row=0, column=0, sticky=tk.W, pady=5)
        username_entry = ttk.Entry(frame, font=("Arial", 10), width=25)
        username_entry.grid(row=0, column=1, sticky=tk.W, pady=5, padx=10)
        
        ttk.Label(frame, text="密码:", font=("Arial", 10)).grid(row=1, column=0, sticky=tk.W, pady=5)
        password_entry = ttk.Entry(frame, font=("Arial", 10), width=25, show="*")
        password_entry.grid(row=1, column=1, sticky=tk.W, pady=5, padx=10)
        
        ttk.Label(frame, text="角色:", font=("Arial", 10)).grid(row=2, column=0, sticky=tk.W, pady=5)
        role_var = tk.StringVar(value="user")
        role_combobox = ttk.Combobox(frame, textvariable=role_var, state="readonly", font=("Arial", 10), width=23)
        role_combobox['values'] = ["普通用户", "管理员"]
        role_combobox.current(0)
        role_combobox.grid(row=2, column=1, sticky=tk.W, pady=5, padx=10)
        
        def do_add():
            username = username_entry.get().strip()
            password = password_entry.get()
            role = 'admin' if role_var.get() == '管理员' else 'user'
            
            if not username or not password:
                messagebox.showerror("错误", "用户名和密码不能为空！")
                return
            
            if self.data_manager.add_user(username, password, role):
                messagebox.showinfo("成功", "账号创建成功！")
                self._refresh_user_list()
                dialog.destroy()
            else:
                messagebox.showerror("错误", "用户名已存在！")
        
        btn_frame = ttk.Frame(frame)
        btn_frame.grid(row=3, column=0, columnspan=2, pady=20)
        
        ttk.Button(btn_frame, text="确认", command=do_add, width=12).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="取消", command=dialog.destroy, width=12).pack(side=tk.RIGHT, padx=5)
    
    def _show_edit_password_dialog(self):
        selected = self.user_tree.selection()
        if not selected:
            messagebox.showwarning("警告", "请先选择一个用户！")
            return
        
        item = selected[0]
        values = self.user_tree.item(item, 'values')
        username = values[0]
        
        dialog = Toplevel(self.root)
        dialog.title(f"修改密码 - {username}")
        dialog.geometry("350x150")
        dialog.resizable(False, False)
        dialog.transient(self.root)
        dialog.grab_set()
        
        frame = ttk.Frame(dialog, padding=20)
        frame.pack(fill=tk.BOTH, expand=True)
        
        ttk.Label(frame, text="新密码:", font=("Arial", 10)).grid(row=0, column=0, sticky=tk.W, pady=5)
        new_pwd_entry = ttk.Entry(frame, font=("Arial", 10), width=25, show="*")
        new_pwd_entry.grid(row=0, column=1, sticky=tk.W, pady=5, padx=10)
        
        ttk.Label(frame, text="确认密码:", font=("Arial", 10)).grid(row=1, column=0, sticky=tk.W, pady=5)
        confirm_pwd_entry = ttk.Entry(frame, font=("Arial", 10), width=25, show="*")
        confirm_pwd_entry.grid(row=1, column=1, sticky=tk.W, pady=5, padx=10)
        
        def do_change():
            new_pwd = new_pwd_entry.get()
            confirm_pwd = confirm_pwd_entry.get()
            
            if not new_pwd:
                messagebox.showerror("错误", "密码不能为空！")
                return
            
            if new_pwd != confirm_pwd:
                messagebox.showerror("错误", "两次输入的密码不一致！")
                return
            
            if self.data_manager.update_password(username, new_pwd):
                messagebox.showinfo("成功", "密码修改成功！")
                self._refresh_user_list()
                dialog.destroy()
            else:
                messagebox.showerror("错误", "密码修改失败！")
        
        btn_frame = ttk.Frame(frame)
        btn_frame.grid(row=2, column=0, columnspan=2, pady=20)
        
        ttk.Button(btn_frame, text="确认", command=do_change, width=12).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="取消", command=dialog.destroy, width=12).pack(side=tk.RIGHT, padx=5)
    
    def _reset_user_password(self):
        selected = self.user_tree.selection()
        if not selected:
            messagebox.showwarning("警告", "请先选择一个用户！")
            return
        
        item = selected[0]
        values = self.user_tree.item(item, 'values')
        username = values[0]
        
        if not messagebox.askyesno("确认", f"确定要重置用户 '{username}' 的密码吗？\n\n新密码将设置为: 123456"):
            return
        
        if self.data_manager.reset_password(username):
            messagebox.showinfo("成功", f"密码已重置为: 123456")
            self._refresh_user_list()
        else:
            messagebox.showerror("错误", "密码重置失败！")
    
    def _delete_user(self):
        selected = self.user_tree.selection()
        if not selected:
            messagebox.showwarning("警告", "请先选择一个用户！")
            return
        
        item = selected[0]
        values = self.user_tree.item(item, 'values')
        username = values[0]
        
        if username == 'admin':
            messagebox.showerror("错误", "不能删除管理员账号！")
            return
        
        if not messagebox.askyesno("确认", f"确定要删除用户 '{username}' 吗？\n\n此操作不可恢复！"):
            return
        
        if self.data_manager.delete_user(username):
            messagebox.showinfo("成功", "用户已删除！")
            self._refresh_user_list()
        else:
            messagebox.showerror("错误", "删除失败！")
    
    def _show_user_management(self):
        if self.user.role == 'admin':
            self.notebook.select(self.user_management_frame)
    
    def _show_about(self):
        messagebox.showinfo("关于", 
            "GGanalysis 抽卡分析系统\n\n"
            "版本: 1.0.0\n\n"
            "功能:\n"
            "- 多游戏抽卡概率计算\n"
            "- 期望、方差、分位点统计\n"
            "- 概率分布图和累积分布图\n"
            "- 历史记录保存与加载\n"
            "- 多模型对比分析\n\n"
            "基于 GGanalysis 库开发"
        )
    
    def _back_to_login(self):
        self.root.destroy()
        self.parent.deiconify()
    
    def _on_close(self):
        self.root.destroy()
        self.parent.quit()

def main():
    root = tk.Tk()
    app = LoginWindow(root)
    root.mainloop()

if __name__ == "__main__":
    main()
