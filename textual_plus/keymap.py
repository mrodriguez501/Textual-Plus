from textual.binding import Binding


BINDINGS = [
    Binding("ctrl+/", "show_footer_actions", "All Actions"),
    Binding("ctrl+s", "save_file", "Save"),
    Binding("f3", "close_buffer", "Close File"),
    Binding("ctrl+t", "focus_terminal", "Terminal Zoom"),
    Binding("ctrl+q", "quit", "Quit"),
    Binding("ctrl+k", "show_command_palette", "Commands", show=False),
    Binding("ctrl+shift+o", "show_file_launcher", "Open File", show=False),
    Binding("ctrl+shift+r", "show_recent_files", "Recent Files", show=False),
    Binding("ctrl+f", "search_current_file", "Find In File", show=False),
    Binding("ctrl+shift+f", "search_project", "Project Search", show=False),
    Binding("ctrl+o", "focus_tree", "Tree", show=False),
    Binding("ctrl+e", "focus_editor", "Editor", show=False),
    Binding("ctrl+n", "next_buffer", "Next Tab", show=False),
    Binding("ctrl+p", "previous_buffer", "Prev Tab", show=False),
    Binding("f2", "new_terminal", "New Terminal", show=False),
    Binding("f4", "next_terminal", "Next Terminal", show=False),
    Binding("f5", "previous_terminal", "Prev Terminal", show=False),
    Binding("f6", "close_terminal", "Close Terminal", show=False),
    Binding("ctrl+b", "toggle_terminal", "Toggle Terminal", show=False),
    Binding("ctrl+r", "reload_tree", "Reload Tree", show=False),
]
