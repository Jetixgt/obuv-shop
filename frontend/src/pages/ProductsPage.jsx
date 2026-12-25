import { useCallback, useEffect, useState } from 'react'
import { api } from '../api'
import { useAuth } from '../auth'
import { money } from '../format'
import Layout from '../components/Layout'
import ProductForm from '../components/ProductForm'
import { Confirm } from '../components/Dialog'

// Выделение строки: сначала проверяется остаток, затем скидка больше 15 %
const rowClass = (p) => (p.amount === 0 ? 'absent' : p.discount > 15 ? 'sale' : '')
const NO_FILTERS = { search: '', category_id: '', supplier_id: '', sort: '' }

export default function ProductsPage() {
  const { isAdmin, isStaff } = useAuth()
  const [products, setProducts] = useState(null)
  const [lookups, setLookups] = useState(null)
  const [filters, setFilters] = useState(NO_FILTERS)
  const [editing, setEditing] = useState(null)     // null | 'new' | товар
  const [removing, setRemoving] = useState(null)
  const [error, setError] = useState('')
  const [removeError, setRemoveError] = useState('')

  const load = useCallback(async () => {
    try {
      setProducts(await api('/products', { params: isStaff ? filters : {} }))
      setError('')
    } catch (err) {
      setError(err.message)
    }
  }, [filters, isStaff])

  // небольшая задержка, чтобы не отправлять запрос на каждую букву поиска
  useEffect(() => {
    const timer = setTimeout(load, filters.search ? 250 : 0)
    return () => clearTimeout(timer)
  }, [load, filters.search])

  useEffect(() => {
    if (isStaff) api('/products/lookups').then(setLookups).catch((err) => setError(err.message))
  }, [isStaff])

  const set = (key) => (e) => setFilters({ ...filters, [key]: e.target.value })
  const saved = () => { setEditing(null); load() }

  const remove = async () => {
    try {
      await api(`/products/${removing.id}`, { method: 'DELETE' })
      setRemoving(null)
      load()
    } catch (err) {
      setRemoveError(err.message)
    }
  }

  return (
    <Layout
      title="Товары"
      actions={isAdmin && lookups && <button type="button" onClick={() => setEditing('new')}>Добавить товар</button>}
    >
      {isStaff && (
        <div className="filters">
          <input type="search" aria-label="Поиск" placeholder="Поиск по артикулу, названию, описанию" value={filters.search} onChange={set('search')} />
          <select aria-label="Категория" value={filters.category_id} onChange={set('category_id')}>
            <option value="">Все категории</option>
            {lookups?.categories.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
          </select>
          <select aria-label="Поставщик" value={filters.supplier_id} onChange={set('supplier_id')}>
            <option value="">Все поставщики</option>
            {lookups?.suppliers.map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}
          </select>
          <select aria-label="Сортировка" value={filters.sort} onChange={set('sort')}>
            <option value="">По названию</option>
            <option value="price_asc">Сначала дешевле</option>
            <option value="price_desc">Сначала дороже</option>
            <option value="amount_asc">Остаток по возрастанию</option>
            <option value="amount_desc">Остаток по убыванию</option>
          </select>
        </div>
      )}

      {error && <p className="error" role="alert">{error}</p>}
      {products?.length === 0 && <p>По этим условиям товаров нет. Измените поиск или фильтры.</p>}

      {products?.length > 0 && (
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Артикул</th><th>Товар</th><th>Описание</th><th>Категория</th><th>Поставщик</th>
                <th>Цена</th><th>Скидка</th><th>На складе</th><th>Фото</th>{isAdmin && <th>Действия</th>}
              </tr>
            </thead>
            <tbody>
              {products.map((p) => (
                <tr key={p.id} className={rowClass(p)}>
                  <td>{p.article}</td>
                  <td>{p.name} {p.producer}</td>
                  <td>{p.description}</td>
                  <td>{p.category}</td>
                  <td>{p.supplier}</td>
                  <td className="nowrap">{money(p.final_price)}{p.discount > 0 && <><br /><s>{money(p.price)}</s></>}</td>
                  <td>{p.discount > 0 ? `${p.discount} %` : 'нет'}</td>
                  <td>{p.amount > 0 ? `${p.amount} ${p.unit}` : 'нет'}</td>
                  <td><img src={p.image ? `/api/images/${p.image}` : '/no-photo.svg'} alt={p.image ? p.name : 'Нет фото'} /></td>
                  {isAdmin && (
                    <td className="nowrap">
                      <button type="button" onClick={() => setEditing(p)}>Изменить</button>
                      <button type="button" onClick={() => { setRemoveError(''); setRemoving(p) }}>Удалить</button>
                    </td>
                  )}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {editing && (
        <ProductForm product={editing === 'new' ? null : editing} lookups={lookups} onSaved={saved} onClose={() => setEditing(null)} />
      )}
      {removing && (
        <Confirm
          title="Удалить товар?"
          text={`${removing.name} ${removing.producer}, артикул ${removing.article}. Отменить удаление нельзя.`}
          error={removeError}
          onConfirm={remove}
          onClose={() => setRemoving(null)}
        />
      )}
    </Layout>
  )
}
