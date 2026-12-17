import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import safety
from safety import active
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    ctx, page = safety.new_page(b)
    safety.goto(page)
    q = "() => [...document.querySelectorAll('#block-az-barrio-main-menu > ul > li.dropdown, nav#block-az-barrio-main-menu li.dropdown')].map(li => { const m = li.querySelector('.dropdown-menu'); return m ? (li.querySelector('a').textContent.trim() + ':' + getComputedStyle(m).display + ':' + m.classList.contains('show')) : null; })"
    print("menus initial", page.evaluate(q))
    page.hover("nav#block-az-barrio-main-menu a[href='/web-apps']")
    page.wait_for_timeout(600)
    print("after hover Web&Apps link", page.evaluate(q))
    page.hover("nav#block-az-barrio-main-menu a[href='/web-apps'] + button")
    page.wait_for_timeout(600)
    print("after hover toggle", page.evaluate(q))
    page.mouse.move(600, 600); page.wait_for_timeout(300)
    # popover on Go
    page.hover("#az-persona-menu-button"); page.wait_for_timeout(600)
    print("popover after hover go:", page.evaluate("() => [...document.querySelectorAll('.popover')].map(p => p.textContent.trim() + ' vis=' + (p.getBoundingClientRect().width>0))"))
    page.mouse.move(600, 600); page.wait_for_timeout(500)
    print("popover after leave:", page.evaluate("() => [...document.querySelectorAll('.popover')].map(p => p.textContent.trim())"))
    # feedback form structure
    print(page.evaluate("() => { const f = document.querySelector('form.webform-submission-form'); return f.outerHTML.replace(/\\s+/g,' ').slice(0, 4000); }"))
    print("form action", page.evaluate("() => document.querySelector('form.webform-submission-form').getAttribute('action')"))
    page.mouse.move(100, 100); page.mouse.move(200, 200); page.wait_for_timeout(300)
    print("form action after mousemove", page.evaluate("() => document.querySelector('form.webform-submission-form').getAttribute('action')"))
    page.click("label[for=edit-helpful-no]"); page.wait_for_timeout(600)
    print("after choosing No:", page.evaluate("() => [...document.querySelectorAll('form.webform-submission-form .form-item, form.webform-submission-form .js-form-item')].map(e => e.className.slice(0,60) + ' vis=' + (e.getBoundingClientRect().height>0)).join(' | ')"))
    print("body h", page.evaluate("() => [document.body.clientHeight, document.documentElement.clientHeight]"))
    ctx.close(); b.close()
