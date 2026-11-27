import { Card, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"

interface PagePlaceholderProps {
  title: string
  description: string
}

/** Page temporaire, remplacée par la vraie page dans une tâche suivante. */
export function PagePlaceholder({ title, description }: PagePlaceholderProps) {
  return (
    <main className="flex min-h-svh items-center justify-center p-4">
      <Card className="w-full max-w-md">
        <CardHeader>
          <CardTitle>{title}</CardTitle>
          <CardDescription>{description}</CardDescription>
        </CardHeader>
      </Card>
    </main>
  )
}
