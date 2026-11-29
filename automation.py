import asyncio, threading, time, os, json, random, re
from playwright.async_api import async_playwright

MOBILE_UA = "Mozilla/5.0 (Linux; Android 14; SM-S928B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Mobile Safari/537.36"
VIEWPORT = {"width": 412, "height": 915}
DM_SEL = '[contenteditable="true"][role="textbox"]'

LAUNCH_ARGS = [
    "--disable-dev-shm-usage", "--no-sandbox", "--disable-gpu",
    "--disable-extensions", "--disable-sync",
    "--disable-background-networking",
    "--disable-background-timer-throttling",
    "--disable-renderer-backgrounding", "--mute-audio",
    "--disable-blink-features=AutomationControlled",
]

STEALTH_JS = """
Object.defineProperty(navigator, 'webdriver', {get: () => undefined});
Object.defineProperty(navigator, 'plugins', {get: () => [1,2,3,4,5]});
Object.defineProperty(navigator, 'languages', {get: () => ['en-US','en']});
window.chrome = {runtime: {}};
const origQuery = window.navigator.permissions.query;
window.navigator.permissions.query = (p) => (
    p.name === 'notifications' ?
    Promise.resolve({state: Notification.permission}) :
    origQuery(p)
);
const getParameter = WebGLRenderingContext.prototype.getParameter;
WebGLRenderingContext.prototype.getParameter = function(p) {
    if (p === 37445) return 'Intel Inc.';
    if (p === 37446) return 'Intel Iris OpenGL Engine';
    return getParameter.call(this, p);
};
"""

EMOJI_POOL = ["😆", "😂", "🤣", "🤩", "🥳", "🤪", "😡", "🥶", "🥸"]
HEART_POOL = ["💗", "❤️", "🩷", "💖", "💕", "💞", "💓", "💘", "💝", "❣️", "😍", "🥰"]


def resolve_template(template, target=None):
    """हर call पर placeholders को fresh random values से replace करो।
    बाकी सारा text — spaces, blank lines, newlines — जैसा है वैसा ही रहेगा।"""
    result = template
    result = re.sub(r'\{emoji\}', lambda m: random.choice(EMOJI_POOL), result)
    result = re.sub(r'\{heart\}', lambda m: random.choice(HEART_POOL), result)
    result = re.sub(r'\{random\}', lambda m: str(random.randint(1, 9999)), result)
    if target:
        result = result.replace("{target}", target)
    return result


class IGAutomation:
    def __init__(self, log, state_path="ig_state.json"):
        self.log = log
        self.state_path = state_path
        self.loop = None
        self.thread = None
        self.attack_running = False
        self.namechange_running = False

    def _ensure_loop(self):
        if self.loop is None or not self.loop.is_running():
            self.loop = asyncio.new_event_loop()
            threading.Thread(
                target=lambda: (asyncio.set_event_loop(self.loop), self.loop.run_forever()),
                daemon=True,
            ).start()

    def _submit(self, coro):
        self._ensure_loop()
        return asyncio.run_coroutine_threadsafe(coro, self.loop)

    def has_session(self):
        return os.path.exists(self.state_path)

    def save_state_json(self, content):
        try:
            data = json.loads(content)
            with open(self.state_path, "w") as f:
                json.dump(data, f)
            return True
        except Exception as e:
            self.log(f"❌ Invalid state: {e}")
            return False

    async def _new_context(self, p, headless, with_state=True):
        browser = await p.chromium.launch(headless=headless, args=LAUNCH_ARGS)
        kwargs = dict(
            user_agent=MOBILE_UA, viewport=VIEWPORT,
            is_mobile=True, has_touch=True,
            device_scale_factor=2, color_scheme="dark",
            locale="en-US", timezone_id="Asia/Kolkata",
        )
        if with_state and self.has_session():
            kwargs["storage_state"] = self.state_path
        ctx = await browser.new_context(**kwargs)
        await ctx.add_init_script(STEALTH_JS)
        return browser, ctx

    # ---------------- LOGIN ----------------
    async def _login_async(self, username, password):
        async with async_playwright() as p:
            browser, ctx = await self._new_context(p, headless=False, with_state=False)
            page = await ctx.new_page()
            try:
                self.log("🔐 IG login खुल रहा है...")
                await page.goto("https://www.instagram.com/", timeout=60000)
                await page.wait_for_selector('input[name="username"]', timeout=30000)
                await page.fill('input[name="username"]', username)
                await page.fill('input[name="password"]', password)
                await page.click('button[type="submit"]')
                await page.wait_for_url("**/", timeout=90000)
                await asyncio.sleep(3)
                await ctx.storage_state(path=self.state_path)
                self.log("✅ Login OK, state saved")
                return True
            except Exception as e:
                self.log(f"❌ Login fail: {e}")
                return False
            finally:
                await browser.close()

    def login(self, username, password):
        return self._submit(self._login_async(username, password)).result(timeout=180)

    # ---------------- ATTACK ----------------
    async def _attack_loop(self, url, template, delay):
        async with async_playwright() as p:
            browser, ctx = await self._new_context(p, headless=False)
            page = await ctx.new_page()
            try:
                await page.goto("https://www.instagram.com/", timeout=60000)
                await page.goto(url, timeout=60000)
                await page.wait_for_selector(DM_SEL, timeout=30000)
                self.log(f"✅ Attack ready | {delay}s delay")
                await page.mouse.wheel(0, random.randint(80, 200))
                await asyncio.sleep(random.uniform(0.8, 1.5))

                cycle_start = time.time()
                sent = 0
                while self.attack_running:
                    if time.time() - cycle_start >= 60:
                        try:
                            self.log(f"🔄 Reload (sent {sent})")
                            await page.reload(timeout=60000)
                            await page.wait_for_selector(DM_SEL, timeout=30000)
                        except Exception as e:
                            self.log(f"⚠️ Reload: {e}")
                        cycle_start = time.time()
                        continue

                    msg = resolve_template(template)
                    try:
                        if not await page.locator(DM_SEL).is_visible():
                            try:
                                await page.press(DM_SEL, 'Enter')
                            except Exception:
                                pass
                            await asyncio.sleep(0.2)
                            continue
                        await page.click(DM_SEL)
                        await page.fill(DM_SEL, msg)
                        await page.press(DM_SEL, 'Enter')
                        sent += 1
                        preview = msg.replace("\n", " ↵ ")[:90]
                        self.log(f"📤 #{sent}: {preview}")
                    except Exception as e:
                        self.log(f"❌ Send: {e}")

                    await asyncio.sleep(delay + random.uniform(-0.03, 0.05))
            finally:
                await browser.close()

    def start_attack(self, url, template, delay=0.24):
        self.attack_running = True
        self._submit(self._attack_loop(url, template, delay))

    # ---------------- NAME CHANGER ----------------
    async def _name_loop(self, url, template, target, interval):
        async with async_playwright() as p:
            browser, ctx = await self._new_context(p, headless=False)
            page = await ctx.new_page()
            try:
                await page.goto("https://www.instagram.com/", timeout=60000)
                await page.goto(url, timeout=60000)
                await page.wait_for_selector(DM_SEL, timeout=30000)
                self.log(f"✅ NameChanger ready | every {interval}s | {template[:40]}")

                count = 0
                while self.namechange_running:
                    new_name = resolve_template(template, target)[:75]
                    try:
                        await page.click('header', timeout=5000)
                        await asyncio.sleep(random.uniform(1.5, 2.5))

                        clicked = False
                        for txt in ['Change group name', 'Edit name', 'Change name', 'Edit']:
                            try:
                                el = await page.query_selector(f'text="{txt}"')
                                if el:
                                    await el.click()
                                    clicked = True
                                    break
                            except Exception:
                                pass

                        if not clicked:
                            try:
                                await page.click('[aria-label="Options"]', timeout=3000)
                                await asyncio.sleep(1)
                                el = await page.query_selector('text="Change group name"')
                                if el:
                                    await el.click()
                            except Exception:
                                pass

                        await asyncio.sleep(1)
                        name_input = None
                        for sel in ['input[name="name"]',
                                    'input[placeholder*="ame"]',
                                    'input[maxlength]']:
                            try:
                                name_input = await page.query_selector(sel)
                                if name_input:
                                    break
                            except Exception:
                                pass

                        if name_input:
                            await name_input.click()
                            await page.keyboard.press("Control+A")
                            await page.keyboard.press("Backspace")
                            await name_input.type(new_name, delay=random.randint(40, 90))
                            await asyncio.sleep(random.uniform(0.4, 0.9))
                            try:
                                save = await page.query_selector('button:has-text("Save")') or \
                                       await page.query_selector('button:has-text("Done")')
                                if save:
                                    await save.click()
                                count += 1
                                self.log(f"✏️ #{count}: {new_name}")
                            except Exception:
                                pass

                        try:
                            await page.press('body', 'Escape')
                        except Exception:
                            pass
                        await asyncio.sleep(1)
                    except Exception as e:
                        self.log(f"❌ Name err: {e}")

                    for _ in range(int(interval)):
                        if not self.namechange_running:
                            break
                        await asyncio.sleep(1)
            finally:
                await browser.close()

    def start_namechange(self, url, template, target, interval=600):
        self.namechange_running = True
        self._submit(self._name_loop(url, template, target, interval))

    def stop_all(self):
        self.attack_running = False
        self.namechange_running = False
