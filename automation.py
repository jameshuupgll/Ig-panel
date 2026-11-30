import asyncio, threading, time, os, json, random, re
from notte_sdk import NotteClient
from playwright.async_api import async_playwright

NOTTE_API_KEY = "sk-notte-org-7c031985c4534250a99fae2d61a451656af80562c4ad4c988146de1ad3dbf69a"
DM_SEL = '[contenteditable="true"][role="textbox"]'
EMOJI_POOL = ["😆", "😂", "🤣", "🤩", "🥳", "🤪", "😡", "🥶", "🥸"]
HEART_POOL = ["💗", "❤️", "🩷", "💖", "💕", "💞", "💓", "💘", "💝", "❣️", "😍", "🥰"]

def resolve_template(template, target=None):
    result = template
    result = re.sub(r'\{emoji\}', lambda m: random.choice(EMOJI_POOL), result)
    result = re.sub(r'\{heart\}', lambda m: random.choice(HEART_POOL), result)
    result = re.sub(r'\{random\}', lambda m: str(random.randint(1, 9999)), result)
    if target: result = result.replace("{target}", target)
    return result

class IGAutomation:
    def __init__(self, log_func, state_path, session_name):
        self.log_func = log_func
        self.state_path = state_path
        self.session_name = session_name
        self.loop = None
        self.thread = None
        self.attack_running = False
        self.namechange_running = False
        self.logs = []
        self.notte_client = NotteClient(api_key=NOTTE_API_KEY)

    def _log(self, msg):
        ts = time.strftime("%H:%M:%S")
        line = f"[{ts}] {msg}"
        self.logs.append(line)
        if len(self.logs) > 100: self.logs = self.logs[-100:]
        self.log_func(self.session_name, line)

    def _ensure_loop(self):
        if self.loop is None or not self.loop.is_running():
            self.loop = asyncio.new_event_loop()
            threading.Thread(target=lambda: (asyncio.set_event_loop(self.loop), self.loop.run_forever()), daemon=True).start()

    def _submit(self, coro):
        self._ensure_loop()
        return asyncio.run_coroutine_threadsafe(coro, self.loop)

    def has_session(self):
        return os.path.exists(self.state_path)

    def save_sessionid(self, sessionid):
        sessionid = sessionid.strip()
        if not sessionid: return False, "Session ID खाली है!"
        if len(sessionid) < 20: return False, "Session ID बहुत छोटी है।"
        if ' ' in sessionid: return False, "Session ID में स्पेस नहीं होना चाहिए!"
            
        state = {
            "cookies": [{"name": "sessionid", "value": sessionid, "domain": ".instagram.com", "path": "/", "expires": int(time.time()) + 31536000, "httpOnly": True, "secure": True, "sameSite": "None"}],
            "origins": [],
        }
        try:
            with open(self.state_path, "w") as f: json.dump(state, f)
            return True, "Saved"
        except Exception as e: return False, str(e)

    async def _attack_loop(self, url, template, target, delay):
        while self.attack_running:
            try:
                with self.notte_client.Session(idle_timeout_minutes=15) as session:
                    self._log("🌐 Browser connected")
                    async with async_playwright() as p:
                        # session.cdp_url() का इस्तेमाल (एरर फिक्स)
                        browser = await p.chromium.connect_over_cdp(session.cdp_url())
                        context = browser.contexts[0] if browser.contexts else await browser.new_context()
                        if os.path.exists(self.state_path):
                            with open(self.state_path, 'r') as f: state = json.load(f)
                            if state.get('cookies'): await context.add_cookies(state.get('cookies'))
                        page = context.pages[0] if context.pages else await context.new_page()
                        await page.goto("https://www.instagram.com/", timeout=60000)
                        await page.goto(url, timeout=60000)
                        await page.wait_for_selector(DM_SEL, timeout=30000)
                        self._log(f"✅ Attack ready | {delay}s delay")
                        cycle_start = time.time(); sent = 0
                        while self.attack_running and (time.time() - cycle_start < 840):
                            msg = resolve_template(template, target)
                            try:
                                if await page.locator(DM_SEL).is_visible():
                                    await page.click(DM_SEL); await page.fill(DM_SEL, msg); await page.press(DM_SEL, 'Enter')
                                    sent += 1; self._log(f"📤 #{sent}: Sent")
                            except Exception as e: self._log(f"❌ Send error: {e}")
                            await asyncio.sleep(delay + random.uniform(-0.03, 0.05))
            except Exception as e:
                self._log(f"❌ Error: {e}"); await asyncio.sleep(5)

    def start_attack(self, url, template, target, delay=0.24):
        self.attack_running = True
        self._submit(self._attack_loop(url, template, target, delay))

    async def _name_loop(self, url, template, target, interval):
        while self.namechange_running:
            try:
                with self.notte_client.Session(idle_timeout_minutes=15) as session:
                    self._log("🌐 NameChanger connected")
                    async with async_playwright() as p:
                        browser = await p.chromium.connect_over_cdp(session.cdp_url())
                        context = browser.contexts[0] if browser.contexts else await browser.new_context()
                        if os.path.exists(self.state_path):
                            with open(self.state_path, 'r') as f: state = json.load(f)
                            if state.get('cookies'): await context.add_cookies(state.get('cookies'))
                        page = context.pages[0] if context.pages else await context.new_page()
                        await page.goto("https://www.instagram.com/", timeout=60000)
                        await page.goto(url, timeout=60000)
                        await page.wait_for_selector(DM_SEL, timeout=30000)
                        self._log(f"✅ NameChanger ready | every {interval}s")
                        count = 0; cycle_start = time.time()
                        while self.namechange_running and (time.time() - cycle_start < 840):
                            new_name = resolve_template(template, target)[:75]
                            try:
                                await page.click('header', timeout=5000); await asyncio.sleep(random.uniform(1.5, 2.5))
                                clicked = False
                                for txt in ['Change group name', 'Edit name', 'Change name', 'Edit']:
                                    try:
                                        el = await page.query_selector(f'text="{txt}"')
                                        if el: await el.click(); clicked = True; break
                                    except: pass
                                if not clicked:
                                    try:
                                        await page.click('[aria-label="Options"]', timeout=3000); await asyncio.sleep(1)
                                        el = await page.query_selector('text="Change group name"')
                                        if el: await el.click()
                                    except: pass
                                await asyncio.sleep(1)
                                name_input = None
                                for sel in ['input[name="name"]', 'input[placeholder*="ame"]', 'input[maxlength]']:
                                    try:
                                        name_input = await page.query_selector(sel)
                                        if name_input: break
                                    except: pass
                                if name_input:
                                    await name_input.click(); await page.keyboard.press("Control+A"); await page.keyboard.press("Backspace")
                                    await name_input.type(new_name, delay=random.randint(40, 90)); await asyncio.sleep(random.uniform(0.4, 0.9))
                                    try:
                                        save = await page.query_selector('button:has-text("Save")') or await page.query_selector('button:has-text("Done")')
                                        if save: await save.click()
                                        count += 1; self._log(f"✏️ #{count}: {new_name}")
                                    except: pass
                                try: await page.press('body', 'Escape')
                                except: pass
                                await asyncio.sleep(1)
                            except Exception as e: self._log(f"❌ Name err: {e}")
                            for _ in range(int(interval)):
                                if not self.namechange_running or (time.time() - cycle_start >= 840): break
                                await asyncio.sleep(1)
            except Exception as e:
                self._log(f"❌ Error: {e}"); await asyncio.sleep(5)

    def start_namechange(self, url, template, target, interval=600):
        self.namechange_running = True
        self._submit(self._name_loop(url, template, target, interval))

    def stop_all(self):
        self.attack_running = False
        self.namechange_running = False
