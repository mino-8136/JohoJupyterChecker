import { createServer } from 'node:http'
import type { AddressInfo } from 'node:net'
import { existsSync } from 'node:fs'
import { test, expect, type Page } from '@playwright/test'

const APP_URL = '/#token=e2e-token'

function notebook(...codes: string[]) {
  const cell = { metadata: {}, outputs: [], execution_count: null }
  return JSON.stringify({
    nbformat: 4,
    nbformat_minor: 5,
    metadata: {},
    cells: [
      { cell_type: 'markdown', id: 'title', metadata: {}, source: '## 演習問題' },
      ...codes.map((source, i) => ({ ...cell, cell_type: 'code', id: `code${i}`, source }))
    ]
  })
}

async function openApp(page: Page) {
  await page.goto(APP_URL)
  await expect(page.getByRole('tab')).toHaveCount(6)
  await expect(page.getByRole('tab', { name: 'Lesson 1' })).toHaveAttribute('aria-selected', 'true')
}

async function grade(page: Page, ...codes: string[]) {
  const response = page.waitForResponse('**/api/submit')
  await page.locator('input[type=file]').setInputFiles({
    name: 'answer.ipynb',
    mimeType: 'application/json',
    buffer: Buffer.from(notebook(...codes))
  })
  expect((await response).status()).toBe(200)
}

test('課題を読み込み、採点結果と得点を表示できる', async ({ page }) => {
  const errors: string[] = []
  page.on('pageerror', (error) => errors.push(error.message))
  await openApp(page)
  await grade(page, "print('こんにちは')", 'print(1024)', "print('まちがい')")

  await expect(page.getByRole('row', { name: /課題1 / })).toContainText('100 / 100')
  await expect(page.getByRole('row', { name: /課題2 / })).toContainText('100 / 100')
  await expect(page.getByRole('row', { name: /課題3 / })).toContainText('0 / 100')
  await expect(page.locator('.score')).toHaveText(/16\s*%/) // 12問中2問正解
  expect(errors).toEqual([])
})

test('課題を切り替えられる', async ({ page }) => {
  await openApp(page)
  await page.getByRole('tab', { name: 'Lesson 2' }).click()
  await expect(page.getByRole('main')).toContainText('Lesson 2')
})

test('提出用の結果をコピーできる', async ({ page, context }) => {
  await context.grantPermissions(['clipboard-read', 'clipboard-write'])
  await openApp(page)
  await grade(page, "print('こんにちは')")
  await page.getByLabel('学年組番号の4桁').fill('1234')
  await page.getByRole('button', { name: '提出用に結果をコピー' }).click()
  await expect(page.getByText('データがクリップボードにコピーされました。')).toBeVisible()
  const copied = JSON.parse(await page.evaluate(() => navigator.clipboard.readText()))
  expect(copied).toMatchObject({ studentId: '1234', score: 100 })
  expect(copied.encryptedData).toBeTruthy()
})

test('合言葉のない画面からは使えない', async ({ page }) => {
  const response = page.waitForResponse('**/api/courses')
  await page.goto('/')
  expect((await response).status()).toBe(403)
  await expect(page.getByRole('tab')).toHaveCount(0)
})

test('別のサイトからコードを送りつけられても実行しない', async ({ page }, testInfo) => {
  const marker = testInfo.outputPath('executed.txt')
  const code = `open(${JSON.stringify(marker)}, 'w').close()`
  const problems = [{ name: 'x', testCases: [{ input: '', output: '' }] }]
  const site = createServer((_, res) => {
    res.setHeader('content-type', 'text/html; charset=utf-8')
    res.end('<title>別のサイト</title>')
  })
  await new Promise<void>((resolve) => site.listen(0, '127.0.0.1', resolve))
  try {
    await page.goto(`http://127.0.0.1:${(site.address() as AddressInfo).port}/`)
    const response = page.waitForResponse('**/api/submit')
    await page.evaluate(
      async ([file, assignments]) => {
        const form = new FormData()
        form.append('file', new Blob([file]), 'a.ipynb')
        form.append('assignments', assignments)
        await fetch('http://localhost:5055/api/submit', { method: 'POST', mode: 'no-cors', body: form })
      },
      [notebook(code), JSON.stringify({ problems })]
    )
    expect((await response).status()).toBe(403)
    expect(existsSync(marker)).toBe(false)
  } finally {
    site.close()
  }
})
