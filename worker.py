from playwright.async_api import async_playwright

MIN_GAP_SECONDS = 45


async def run_ig_action(session_id: str, thread_id: str, action: str, value: str):
    thread_url = f"https://www.instagram.com/direct/t/{thread_id.strip()}/"

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            viewport={"width": 390, "height": 844},
            user_agent=(
                "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) "
                "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 "
                "Mobile/15E148 Safari/604.1"
            ),
        )

        await context.add_cookies(
            [
                {
                    "name": "sessionid",
                    "value": session_id.strip(),
                    "domain": ".instagram.com",
                    "path": "/",
                    "httpOnly": True,
                    "secure": True,
                }
            ]
        )

        page = await context.new_page()
        await page.goto(thread_url, wait_until="domcontentloaded", timeout=30000)
        await page.wait_for_timeout(4000)

        if "/accounts/login" in page.url:
            await browser.close()
            raise RuntimeError("Session ID invalid ya expire ho chuki hai.")

        if action == "message":
            msg_box = page.locator("textarea, div[contenteditable='true']").last
            await msg_box.click()
            await msg_box.fill(value)
            await page.keyboard.press("Enter")
            await page.wait_for_timeout(2500)

        elif action == "rename":
            info_btn = page.locator(
                "a[href*='/details'], button[aria-label*='info'], button[aria-label*='Details']"
            ).first
            if await info_btn.count() > 0:
                await info_btn.click()
                await page.wait_for_timeout(1800)

            name_input = page.locator(
                "input[placeholder*='name' i], input[aria-label*='name' i]"
            ).first
            if await name_input.count() == 0:
                await browser.close()
                raise RuntimeError("Group rename input nahi mila; UI selector update karein.")

            await name_input.fill(value)
            save_btn = page.locator("button:has-text('Save'), button:has-text('Done')").first
            if await save_btn.count() > 0:
                await save_btn.click()
            else:
                await page.keyboard.press("Enter")
            await page.wait_for_timeout(2500)

        else:
            await browser.close()
            raise ValueError(f"Unknown action: {action}")

        await browser.close()
