/** Test-only preload: observe the official CLI immediately before its screenshot.
 * No rendering, node props, routes or customization are replaced by this probe.
 * The official exporter launches its own Playwright browser and preview server.
 */
import { chromium } from 'playwright';
import { writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { captureDom, preparePage } from './dom.mjs';

const launch = chromium.launch.bind(chromium);
chromium.launch = async (...args) => {
  const browser = await launch(...args);
  const newContext = browser.newContext.bind(browser);
  browser.newContext = async (...args) => {
    const context = await newContext(...args);
    const newPage = context.newPage.bind(context);
    context.newPage = async (...args) => {
      const page = await newPage(...args);
      await preparePage(page);
      const getByTestId = page.getByTestId.bind(page);
      page.getByTestId = (...args) => {
        const locator = getByTestId(...args);
        if (args[0] === 'export-page') {
          const screenshot = locator.screenshot.bind(locator);
          locator.screenshot = async (...args) => {
            const result = await captureDom(page);
            const view = new URL(page.url()).pathname.split('/').filter(Boolean).at(-1);
            writeFileSync(join(process.env.RENDERER_DOM_OUTPUT, `${view}.json`), JSON.stringify(result));
            return screenshot(...args);
          };
        }
        return locator;
      };
      return page;
    };
    return context;
  };
  return browser;
};
