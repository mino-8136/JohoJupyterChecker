import CryptoJS from 'crypto-js'
import type { Problem } from './Commons'

// 問題データの書き換えに気づくための値。採点すると testCases が結果で上書きされるため、
// 必ず採点前(課題データを受け取った直後)に計算する。
export function calculateProblemsHash(problems: Problem[]): string {
  return CryptoJS.SHA256(JSON.stringify(problems)).toString().slice(0, 6)
}
