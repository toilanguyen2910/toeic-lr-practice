import { describe, expect, it } from 'vitest'
import { VOCAB_BANK } from './index'

/**
 * MỖI TỪ PHẢI CÓ FILE MP3 RIÊNG.
 *
 * Vì sao cần test này: bản đầu dùng `SpeechSynthesis` của trình duyệt. Máy không
 * cài giọng tiếng Anh thì bấm loa KHÔNG NGHE GÌ — người dùng báo đúng lỗi đó,
 * nhưng test trên máy phát triển (có sẵn giọng) không tái hiện được.
 *
 * Nay âm thanh là file tĩnh trong `public/audio/vocab/`. Thiếu một file là một
 * từ câm. Test này chặn đúng trường hợp đó.
 *
 * Cách đọc file: dùng `import.meta.glob` của Vite thay vì `node:fs`.
 * `tsconfig.app.json` chỉ khai báo kiểu cho môi trường trình duyệt, nên
 * `node:fs`/`process` làm `tsc` báo lỗi. `import.meta.glob` chạy được cả trong
 * Vitest (qua Vite) lẫn trong `tsc`, và không cần thêm `@types/node`.
 */
const audioFiles = import.meta.glob('/public/audio/vocab/*.mp3', {
  query: '?url',
  import: 'default',
}) as Record<string, () => Promise<string>>

describe('Âm thanh từ vựng', () => {
  /** Tập `v-XXXX` có file MP3. */
  const available = new Set(
    Object.keys(audioFiles).map((path) => path.replace(/^.*\//u, '').replace(/\.mp3$/u, '')),
  )

  it('mọi từ đều có file MP3', () => {
    const missing = VOCAB_BANK.words.filter((word) => !available.has(word.id))
    expect(
      missing.map((w) => `${w.id} (${w.word})`),
      `${missing.length} từ thiếu file âm thanh`,
    ).toEqual([])
  })

  it('không có file MP3 thừa ngoài ngân hàng', () => {
    const ids = new Set(VOCAB_BANK.words.map((w) => w.id))
    const extra = [...available].filter((id) => !ids.has(id))
    expect(extra, `${extra.length} file thừa`).toEqual([])
  })

  it('số file khớp số từ', () => {
    expect(available.size).toBe(VOCAB_BANK.words.length)
  })
})
