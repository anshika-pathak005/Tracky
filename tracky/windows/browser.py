"""Read Chromium's toolbar via UI Automation, without interacting with the page."""
from tracky.core.websites import UNKNOWN, domain_from_address


class BrowserReader:
    def __init__(self):
        self.desktop = None

    def read(self, hwnd):
        try:
            if self.desktop is None:
                from pywinauto import Desktop
                self.desktop = Desktop(backend='uia')
            root = self.desktop.window(handle=hwnd).wrapper_object()
            # Only inspect browser chrome, never edit controls inside web documents.
            queue = [(root, 0)]
            while queue:
                node, depth = queue.pop(0)
                info = node.element_info
                if info.control_type == 'Document' or depth > 12:
                    continue
                if info.control_type == 'Edit':
                    if info.automation_id == 'addressEditBox' or info.name.lower() in (
                        'address and search bar', 'search or enter web address', 'address bar'):
                        if node.has_keyboard_focus():
                            return UNKNOWN  # User may be typing an uncommitted URL.
                        return domain_from_address(node.iface_value.CurrentValue)
                    continue
                queue.extend((child, depth + 1) for child in node.children())
        except Exception:
            # UIA failures must not interrupt application tracking.
            self.desktop = None
        return UNKNOWN
