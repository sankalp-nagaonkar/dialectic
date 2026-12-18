"""Opt-in billable smoke: uses real Pi model + Parallel. Run as a script, not in discovery."""
from playwright.sync_api import sync_playwright, expect

if __name__=='__main__':
 with sync_playwright() as p:
    browser=p.chromium.launch(channel='chrome',headless=True); page=browser.new_page(viewport={'width':1440,'height':950})
    page.on('pageerror',lambda e: print('Page error:',e,flush=True))
    page.goto('http://127.0.0.1:8765'); page.get_by_role('button',name='Try an example').click()
    brief=page.get_by_label('Founder brief'); assert 'weekend trip' in brief.input_value()
    brief.fill('Quick integration check: investigate whether DJI LightCut already offers automatic highlight selection for travel video. Use one official source. Keep each answer and memo under 60 words.'); page.get_by_role('spinbutton',name='Rounds',exact=True).fill('1'); page.get_by_label('Pause after each round').check();page.get_by_role('button',name='Start debate').click()
    page.get_by_role('button',name='Pause after turn').click(timeout=20000)
    resume=page.get_by_role('button',name='Resume debate'); expect(resume).to_be_visible(timeout=210000); print('Paused after Explorer',flush=True)
    page.get_by_label('Send founder note to').select_option('Researcher'); page.get_by_label('Founder note',exact=True).fill('Use the official DJI LightCut page; distinguish advertised features from user demand.'); page.get_by_role('button',name='Queue note').click();expect(page.get_by_text('Note 1 · Researcher')).to_be_visible();resume.click()
    expect(page.get_by_text('Researcher: delivered R1',exact=True)).to_be_visible(timeout=120000)
    expect(resume).to_be_visible(timeout=240000); print('Paused after Researcher, note delivered',flush=True)
    page.get_by_label('Send founder note to').select_option('Both'); page.get_by_label('Founder note',exact=True).fill('Keep the experiment inexpensive.');page.get_by_role('button',name='Queue note').click();expect(page.get_by_text('Note 2 · Both')).to_be_visible();resume.click()
    expect(page.get_by_role('button',name='Download run record')).to_be_visible(timeout=240000); assert 'Finished' in page.get_by_label('Debate controls').inner_text(); print('Finished live debate',flush=True); browser.close()
