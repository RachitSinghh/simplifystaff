"use client"

import { IconChevronDown, IconChevronUp } from "@tabler/icons-react"

import { Skeleton } from "@workspace/ui/components/skeleton"

type Column<Row> = {
  key: string
  header: string
  cell: (row: Row) => React.ReactNode
  sort?: "ascending" | "descending"
}

type DataTableProps<Row> = {
  label: string
  columns: Column<Row>[]
  rows: Row[]
  rowKey: (row: Row) => string
  emptyMessage: string
  onRowClick?: (row: Row) => void
  loading?: boolean
}

const SKELETON_ROWS = 5

function DataTable<Row>({
  label,
  columns,
  rows,
  rowKey,
  emptyMessage,
  onRowClick,
  loading = false,
}: DataTableProps<Row>) {
  function openOnKey(event: React.KeyboardEvent, row: Row) {
    if (event.target !== event.currentTarget) return
    if (event.key !== "Enter" && event.key !== " ") return
    event.preventDefault()
    onRowClick?.(row)
  }

  return (
    <div className="w-full overflow-x-auto">
      <table aria-label={label} aria-busy={loading} className="w-full text-left">
        <thead className="bg-surface-soft">
          <tr className="h-11">
            {columns.map((column) => (
              <th
                key={column.key}
                scope="col"
                aria-sort={column.sort}
                className="px-4 text-[13px] font-medium text-muted-foreground uppercase"
              >
                <span className="inline-flex items-center gap-1">
                  {column.header}
                  {column.sort === "ascending" && <IconChevronUp size={16} />}
                  {column.sort === "descending" && <IconChevronDown size={16} />}
                </span>
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {loading
            ? Array.from({ length: SKELETON_ROWS }, (_, index) => (
                <tr key={index} className="h-12 border-b border-hairline">
                  {columns.map((column) => (
                    <td key={column.key} className="px-4">
                      <Skeleton className="h-4 w-3/4" />
                    </td>
                  ))}
                </tr>
              ))
            : rows.map((row) => (
                <tr
                  key={rowKey(row)}
                  tabIndex={onRowClick ? 0 : undefined}
                  onClick={onRowClick && (() => onRowClick(row))}
                  onKeyDown={onRowClick && ((event) => openOnKey(event, row))}
                  className="h-12 border-b border-hairline text-sm text-ink -outline-offset-2 hover:bg-surface-card focus-visible:outline-2 focus-visible:outline-ink data-clickable:cursor-pointer"
                  data-clickable={onRowClick ? "" : undefined}
                >
                  {columns.map((column) => (
                    <td key={column.key} className="px-4">
                      {column.cell(row)}
                    </td>
                  ))}
                </tr>
              ))}
        </tbody>
      </table>
      {!loading && rows.length === 0 && (
        <p className="p-8 text-center text-base text-muted-foreground">
          {emptyMessage}
        </p>
      )}
    </div>
  )
}

export { DataTable, type Column }
