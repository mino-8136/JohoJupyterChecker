import { test, expect } from '@playwright/test'

const APP_URL = 'http://localhost:5056/#token=e2e-token'

test('ネット接続なしで、自作のコースの課題を表示できる', async ({ page }) => {
  const outside: string[] = []
  page.on('request', (request) => {
    if (new URL(request.url()).hostname !== 'localhost') outside.push(request.url())
  })
  await page.goto(APP_URL)

  await expect(page.getByTestId('mode')).toContainText('オフライン')
  await expect(page.getByRole('tab')).toHaveCount(1)
  await expect(page.getByRole('main')).toContainText('自作の課題')
  await expect(page.getByRole('row', { name: /課題1 / })).toContainText('0 / 100')
  expect(outside).toEqual([])
})

test('形式が正しくない課題ファイルの名前を知らせる', async ({ page }) => {
  await page.goto(APP_URL)
  await expect(page.getByText('読み込めなかった課題があります')).toContainText('lesson02.json')
})
