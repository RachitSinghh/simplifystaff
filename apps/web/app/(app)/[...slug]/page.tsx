import { notFound } from "next/navigation"

import { NAV_ITEMS } from "@/lib/roles"

export default async function PlaceholderPage({
  params,
}: {
  params: Promise<{ slug: string[] }>
}) {
  const { slug } = await params
  const item = NAV_ITEMS.find(
    (navItem) => navItem.href === `/${slug.join("/")}`
  )
  if (!item) notFound()
  return (
    <p className="text-sm text-muted-foreground">
      {item.label} is coming soon.
    </p>
  )
}
