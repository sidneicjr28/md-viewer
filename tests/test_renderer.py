from md_viewer.renderer import code_css, render_markdown


def test_headings_and_tables():
    html = render_markdown("# Title\n\n|a|b|\n|-|-|\n|1|2|")
    assert '<h1 id="title">Title</h1>' in html
    assert "<table>" in html


def test_task_lists():
    html = render_markdown("- [x] done\n- [ ] todo")
    assert "checked disabled> " in html
    assert html.count("class='task'") == 2


def test_fenced_code_is_highlighted():
    assert 'class="codehilite"' in render_markdown("```python\nx = 1\n```")
    assert ".codehilite" in code_css()
