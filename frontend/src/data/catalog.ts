import data from "./products.json"

export type CategoryId = "high-tech" | "electromenager" | "maison-deco"

export interface Product {
  id: string
  name: string
  slug: string
  category: CategoryId
  description: string
  price: number
  oldPrice: number | null
  currency: string
  image: string
  stock: number
  status: string
  featured: boolean
  badge: string | null
}

export interface Category {
  id: CategoryId
  label: string
  tagline: string
}

/** Ordre d'affichage des catégories sur la landing. */
export const CATEGORIES: Category[] = [
  { id: "high-tech", label: "High-tech", tagline: "Audio, charge et accessoires du quotidien." },
  { id: "electromenager", label: "Électroménager", tagline: "La cuisine et l'entretien, sans effort." },
  { id: "maison-deco", label: "Maison & déco", tagline: "Lumière, rangement et petites touches." },
]

export const PRODUCTS = data.products as Product[]

export function productsByCategory(category: CategoryId): Product[] {
  return PRODUCTS.filter((product) => product.category === category)
}

export function findProduct(id: string): Product {
  const product = PRODUCTS.find((item) => item.id === id)
  if (!product) throw new Error(`Produit introuvable : ${id}`)
  return product
}

const ariary = new Intl.NumberFormat("fr-FR", { maximumFractionDigits: 0 })

/** 125000 → « 125 000 Ar » */
export function formatPrice(amount: number): string {
  return `${ariary.format(amount)} Ar`
}
