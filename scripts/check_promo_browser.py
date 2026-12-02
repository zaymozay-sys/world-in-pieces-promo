"""Exercise the standalone RU/EN promo with real Chromium rendering."""
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
URL = (ROOT / 'index.html').as_uri()
SIZES = [(320,568,True), (390,844,True), (568,320,True),
         (768,1024,True), (1024,800,False), (1280,800,False), (1440,900,False)]

def check_layout(page, width, lang):
    info = page.evaluate(r"""lang => {
      const root = document.querySelector(lang === 'ru' ? '#promo-russian' : '#promo-english');
      const grids = [...root.querySelectorAll('.grid')].filter(e => e.getClientRects().length);
      return {viewport:document.documentElement.clientWidth, scroll:document.documentElement.scrollWidth,
        grids:grids.length, multi:grids.filter(e=>getComputedStyle(e).gridTemplateColumns.trim().split(/\s+/).length>1).length,
        images:root.querySelectorAll('img[src]').length,
        zoomable:root.querySelectorAll('img[src].promo-zoomable').length};
    }""", lang)
    assert info['scroll'] <= info['viewport'] + 2, (width,lang,info)
    assert info['images'] == info['zoomable'] and info['images'] > 0, info
    assert info['grids'] > 0, info
    if width <= 1100:
        assert info['multi'] == 0, (width,lang,info)

def check_image(page, image):
    expected = image.get_attribute('data-full') or image.get_attribute('src')
    image.click()
    page.wait_for_function("""() => {
      const im=document.querySelector('.lb-stage img');
      return document.querySelector('#lb').classList.contains('on') && im.complete && im.naturalWidth > 0;
    }""")
    lightbox = page.locator('.lb-stage img')
    assert lightbox.get_attribute('src') == expected, expected
    page.wait_for_function("() => !!document.querySelector('.lb-stage img').style.width")
    # Small game icons can already be at the 4x limit when opened on desktop.
    # Zoom out first so the increase is testable at every viewport.
    initial = lightbox.evaluate('e => e.getBoundingClientRect().width')
    page.locator('.lb-minus').click()
    page.wait_for_function('w => document.querySelector(".lb-stage img").getBoundingClientRect().width < w', arg=initial)
    before = lightbox.evaluate('e => e.getBoundingClientRect().width')
    page.locator('.lb-plus').click()
    page.wait_for_function('w => document.querySelector(".lb-stage img").getBoundingClientRect().width > w', arg=before)
    page.locator('.lb-fit').click()
    page.keyboard.press('Escape')
    assert page.locator('#lb').get_attribute('aria-hidden') == 'true'

with sync_playwright() as p:
    browser = p.chromium.launch()
    for width,height,touch in SIZES:
        page = browser.new_page(viewport={'width':width,'height':height},has_touch=touch,is_mobile=touch,reduced_motion='reduce')
        errors = []
        page.on('pageerror',lambda exc: errors.append(str(exc)))
        for lang,name in [('ru','Альдар'),('en','Aldar')]:
            page.goto(URL+'#promo-'+lang+'-gallery',wait_until='domcontentloaded')
            page.wait_for_function("lang => document.documentElement.lang === lang",arg=lang)
            check_layout(page,width,lang)
            gallery = page.locator('#promo-'+lang+'-gallery')
            check_image(page,gallery.locator('img').first)
            root = page.locator('#promo-russian' if lang=='ru' else '#promo-english')
            # The first full-resolution illustration exercises the data-full path.
            check_image(page,root.locator('img[data-full]').first)
            gems = page.locator('#promo-'+lang+'-gems img')
            assert gems.count() == 10
            for i in (0,9):
                check_image(page,gems.nth(i))
            legend = page.locator('#promo-'+lang+'-legend')
            button = legend.locator('a.promo-legend-button')
            size = button.bounding_box()
            assert size and 43 <= size['height'] <= 96 and size['width'] <= width, (width,lang,size)
            if width in (390,1440):
                legend.locator('summary').click()
                frame = legend.frame_locator('iframe')
                frame.locator('#name').wait_for(state='visible',timeout=45000)
                assert frame.locator('#name').inner_text() == name
                legend.locator('summary').click()
            print(width,height,lang,'OK',flush=True)
        assert not errors, errors
        page.close()
    browser.close()
