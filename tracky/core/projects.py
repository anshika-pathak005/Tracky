"""Best-effort project detection from default VS Code window titles."""
import ntpath

UNKNOWN_PROJECT = 'Unknown project'


def is_editor(path):
    return bool(path) and ntpath.basename(path).lower() == 'code.exe'


def project_from_title(title):
    title = (title or '').strip()
    suffix = ' - Visual Studio Code'
    if title == 'Visual Studio Code':
        return 'No project'
    if not title.endswith(suffix):
        return UNKNOWN_PROJECT
    body = title[:-len(suffix)].strip()
    if ' - ' in body:
        project = body.rsplit(' - ', 1)[1].strip()
        return project.removesuffix(' (Workspace)').strip() or UNKNOWN_PROJECT
    if body in ('Welcome', 'Get Started', 'New Window'):
        return 'No project'
    # A single title segment can be a folder or a standalone editor.
    if body.startswith('Untitled-') or ntpath.splitext(body)[1]:
        return 'Standalone files'
    return body.removesuffix(' (Workspace)').strip() or UNKNOWN_PROJECT
