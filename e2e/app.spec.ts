import { createServer } from 'node:http'
import type { AddressInfo } from 'node:net'
import { existsSync } from 'node:fs'
import CryptoJS from 'crypto-js'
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

// 提出用の結果をコピーし、平文の部分と、復号した中身を返す
async function copyResult(page: Page) {
  await page.context().grantPermissions(['clipboard-read', 'clipboard-write'])
  await page.getByLabel('学年組番号の4桁').fill('1234')
  await page.getByRole('button', { name: '提出用に結果をコピー' }).click()
  await expect(page.getByText('データがクリップボードにコピーされました。')).toBeVisible()
  await page.getByRole('button', { name: 'Ok' }).click()
  const { encryptedData, ...plain } = JSON.parse(
    await page.evaluate(() => navigator.clipboard.readText())
  )
  const decrypted = CryptoJS.AES.decrypt(encryptedData, 'kadaiJudge').toString(CryptoJS.enc.Utf8)
  return { plain, secret: JSON.parse(decrypted) }
}

// Lesson 1 の内容を、配信元から届く途中で書き換える
async function rewriteLesson1(page: Page, rewrite: (assignment: any) => void) {
  await page.route('**/api/assignments', async (route) => {
    const response = await route.fetch()
    const assignment = await response.json()
    if (assignment.id === '1') rewrite(assignment)
    await route.fulfill({ response, json: assignment })
  })
}

test('提出用の結果をコピーできる', async ({ page }) => {
  await openApp(page)
  await grade(page, "print('こんにちは')")
  const { plain, secret } = await copyResult(page)
  expect(plain).toEqual({
    assignmentTitle: 'Lesson 1: 画面表示と四則演算',
    studentId: '1234',
    score: 100
  })
  expect(secret).toEqual({ ...plain, hash: expect.stringMatching(/^[0-9a-f]{6}$/) })
})

test('問題データの値(ハッシュ)は、採点の前後で変わらない', async ({ page }) => {
  let expected = ''
  await rewriteLesson1(page, (assignment) => {
    expected = CryptoJS.SHA256(JSON.stringify(assignment.problems)).toString().slice(0, 6)
  })
  await openApp(page)
  const before = await copyResult(page)
  await grade(page, "print('こんにちは')")
  const after = await copyResult(page)
  await grade(page, "print('まちがい')", 'print(1024)')
  const again = await copyResult(page)

  expect(after.plain.score).toBe(100)
  expect(expected).toMatch(/^[0-9a-f]{6}$/)
  expect([before, after, again].map(({ secret }) => secret.hash)).toEqual([expected, expected, expected])
})

test('問題データを書き換えると、ハッシュが変わる', async ({ page }) => {
  await openApp(page)
  const original = await copyResult(page)
  await rewriteLesson1(page, (assignment) => {
    assignment.problems[0].testCases[0].output = 'かんたんな答え\n'
  })
  await page.reload()
  await expect(page.getByRole('tab')).toHaveCount(6)
  const rewritten = await copyResult(page)
  expect(rewritten.secret.hash).not.toBe(original.secret.hash)
})

test('オンラインで動いていることを表示する', async ({ page }) => {
  await openApp(page)
  await expect(page.getByTestId('mode')).toContainText('オンライン')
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
