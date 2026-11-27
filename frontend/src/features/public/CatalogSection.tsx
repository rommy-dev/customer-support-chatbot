import { cn } from "cn"

import { Badge } from "@/components/ui/badge"
import { CATEGORIES, type Product, PRODUCTS, formatPrice, productsByCategory } from "@/data/catalog"

/** Seuil sous lequel on affiche le stock restant. */
const LOW_STOCK = 10

function discount(product: Product): number | null {
  if (!product.oldPrice || product.oldPrice <= product.price) return null
  return Math.round((1 - product.price / product.oldPrice) * 100)
}

function ProductBadge({ product }: { product: Product }) {
  const off = discount(product)
  if (off) return <Badge variant="accent">−{off}&nbsp;%</Badge>
  if (product.badge === "Populaire") return <Badge>Populaire</Badge>
  if (product.badge === "Nouveau") return <Badge variant="outline" className="border-foreground/20 bg-surface">Nouveau</Badge>
  return null
}

function ProductTile({ product }: { product: Product }) {
  const lowStock = product.stock <= LOW_STOCK

  return (
    <article className="group flex flex-col">
      <div className="relative aspect-square overflow-hidden rounded-xl bg-surface">
        <img
          src={product.image}
          alt={product.name}
          decoding="async"
          className="size-full object-contain p-[12%] mix-blend-multiply transition-transform duration-500 ease-out-expo group-hover:scale-[1.04]"
        />
        <div className="absolute top-3 left-3">
          <ProductBadge product={product} />
        </div>
      </div>

      <div className="mt-4 flex flex-1 flex-col">
        <h4 className="text-base leading-snug font-semibold">{product.name}</h4>
        <p className="mt-1 line-clamp-2 text-sm leading-relaxed text-muted-foreground">
          {product.description}
        </p>
        <div className="mt-auto flex items-baseline gap-2 pt-3">
          <span className="text-lg font-semibold tabular-nums">{formatPrice(product.price)}</span>
          {product.oldPrice && (
            <span className="text-sm text-muted-foreground tabular-nums line-through">
              <span className="sr-only">au lieu de </span>
              {formatPrice(product.oldPrice)}
            </span>
          )}
        </div>
        <p className={cn("mt-1 flex items-center gap-1.5 text-[0.8rem]", lowStock ? "text-foreground" : "text-muted-foreground")}>
          <span
            aria-hidden
            className={cn("size-1.5 rounded-full", lowStock ? "bg-foreground" : "bg-success")}
          />
          {lowStock ? `Plus que ${product.stock} en stock` : "En stock"}
        </p>
      </div>
    </article>
  )
}

export function CatalogSection() {
  return (
    <section id="catalogue" aria-labelledby="catalogue-title" className="bg-background">
      <div className="mx-auto max-w-7xl px-4 pt-20 pb-24 sm:px-6 lg:px-8 lg:pt-28">
        <div className="flex flex-col gap-6 lg:flex-row lg:items-end lg:justify-between">
          <div>
            <h2 id="catalogue-title" className="text-[clamp(2.25rem,4.5vw,3.5rem)] leading-none font-semibold tracking-[-0.03em]">
              Le catalogue
            </h2>
            <p className="mt-4 max-w-xl text-lg text-muted-foreground">
              {PRODUCTS.length} produits répartis en trois rayons. Les prix sont en Ariary.
            </p>
          </div>
        </div>

        {/* Raccourcis vers les rayons, collants sous la navbar */}
        <nav
          aria-label="Rayons"
          className="sticky top-16 z-10 -mx-4 mt-10 border-b bg-background px-4 py-3 sm:-mx-6 sm:px-6 lg:-mx-8 lg:px-8"
        >
          <ul className="flex gap-2 overflow-x-auto [scrollbar-width:none]">
            {CATEGORIES.map((category) => (
              <li key={category.id} className="shrink-0">
                <a
                  href={`#rayon-${category.id}`}
                  className="inline-flex h-9 items-center gap-2 rounded-full border bg-surface px-4 text-sm font-medium transition-colors hover:border-foreground/30"
                >
                  {category.label}
                  <span className="text-muted-foreground tabular-nums">{productsByCategory(category.id).length}</span>
                </a>
              </li>
            ))}
          </ul>
        </nav>

        <div className="mt-4 grid gap-20">
          {CATEGORIES.map((category) => (
            <section key={category.id} id={`rayon-${category.id}`} aria-labelledby={`titre-${category.id}`} className="pt-10">
              <div className="mb-8 flex flex-wrap items-baseline justify-between gap-x-6 gap-y-1">
                <h3 id={`titre-${category.id}`} className="text-2xl font-semibold tracking-[-0.02em] sm:text-3xl">
                  {category.label}
                </h3>
                <p className="text-muted-foreground">{category.tagline}</p>
              </div>
              <div className="grid grid-cols-2 gap-x-4 gap-y-10 sm:gap-x-6 lg:grid-cols-4">
                {productsByCategory(category.id).map((product) => (
                  <ProductTile key={product.id} product={product} />
                ))}
              </div>
            </section>
          ))}
        </div>
      </div>
    </section>
  )
}
