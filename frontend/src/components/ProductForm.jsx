import { useState } from 'react'
import { api } from '../api'
import { photoUrl, shrinkImage } from '../image'
import Dialog, { Message } from './Dialog'

const EMPTY = {
  article: '', name: '', category_id: '', producer_id: '', supplier_id: '', unit_id: '',
  price: '', discount: 0, amount: 0, description: '',
}

export default function ProductForm({ product, lookups, onSaved, onRemove, onClose }) {
  const [form, setForm] = useState(() =>
    Object.fromEntries(Object.keys(EMPTY).map((key) => [key, product?.[key] ?? EMPTY[key]])))
  const [id, setId] = useState(product?.id)
  const [photo, setPhoto] = useState(null)     // { blob, url } выбранного фото
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  const set = (key) => (e) => setForm({ ...form, [key]: e.target.value })

  const choosePhoto = async (e) => {
    const file = e.target.files[0]
    if (!file) return
    try {
      const blob = await shrinkImage(file)
      setPhoto({ blob, url: URL.createObjectURL(blob) })
    } catch {
      e.target.value = ''
      setError('Не удалось открыть фото. Выберите файл в формате JPG или PNG.')
    }
  }

  const select = (key, label, options) => (
    <label>
      {label}
      <select required value={form[key]} onChange={set(key)}>
        <option value="">Выберите</option>
        {options.map((o) => <option key={o.id} value={o.id}>{o.name}</option>)}
      </select>
    </label>
  )

  const submit = async (e) => {
    e.preventDefault()
    setBusy(true)
    setError('')
    const body = {
      ...form,
      ...Object.fromEntries(['category_id', 'producer_id', 'supplier_id', 'unit_id', 'discount', 'amount']
        .map((key) => [key, Number(form[key])])),
      price: String(form.price).replace(',', '.'),
      description: form.description || null,
    }
    try {
      const saved = id
        ? await api(`/products/${id}`, { method: 'PUT', body })
        : await api('/products', { method: 'POST', body })
      setId(saved.id)     // если фото не загрузится, повторное сохранение не создаст второй товар
      if (photo) {
        const data = new FormData()
        data.append('file', photo.blob)
        await api(`/products/${saved.id}/image`, { method: 'POST', body: data })
      }
      onSaved(product ? 'Изменения сохранены.' : 'Товар добавлен.')
    } catch (err) {
      setError(err.message)
      setBusy(false)
    }
  }

  return (
    <Dialog title={product ? `Товар ${product.article}` : 'Новый товар'} onClose={onClose}>
      <form className="grid" onSubmit={submit}>
        <div className="photo-row wide">
          <div className="photo"><img src={photo?.url ?? photoUrl(product?.image)} alt="Фото товара" /></div>
          <label>Фото (JPG или PNG), уменьшается до 300×200<input type="file" accept="image/jpeg,image/png" onChange={choosePhoto} /></label>
        </div>
        {product && <label>ID<input readOnly value={product.id} /></label>}
        <label>Артикул<input required maxLength={20} value={form.article} onChange={set('article')} /></label>
        <label>Наименование<input required maxLength={100} value={form.name} onChange={set('name')} /></label>
        {select('category_id', 'Категория', lookups.categories)}
        {select('producer_id', 'Производитель', lookups.producers)}
        {select('supplier_id', 'Поставщик', lookups.suppliers)}
        {select('unit_id', 'Единица измерения', lookups.units)}
        <label>Цена, ₽<input required inputMode="decimal" value={form.price} onChange={set('price')} /></label>
        <label>Скидка, %<input required type="number" min={0} max={100} value={form.discount} onChange={set('discount')} /></label>
        <label>Количество на складе<input required type="number" min={0} value={form.amount} onChange={set('amount')} /></label>
        <label className="wide">Описание<textarea rows={3} maxLength={500} value={form.description} onChange={set('description')} /></label>
        <div className="buttons wide">
          <button type="button" onClick={onClose}>Отмена</button>
          <button disabled={busy}>Сохранить</button>
          {product && <button type="button" className="danger remove" onClick={onRemove}>Удалить</button>}
        </div>
      </form>
      {error && <Message type="error" text={error} onClose={() => setError('')} />}
    </Dialog>
  )
}
