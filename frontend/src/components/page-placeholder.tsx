import { Card, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { useAuthStore } from "@/stores/auth-store"

interface PagePlaceholderProps {
  title: string
  description: string
}

/** Page temporaire d'un espace, remplacée par la vraie page dans une tâche suivante. */
export function PagePlaceholder({ title, description }: PagePlaceholderProps) {
  const user = useAuthStore((state) => state.user)
  return (
    <div className="flex justify-center py-16">
      <Card className="w-full max-w-md">
        <CardHeader>
          <CardTitle>{title}</CardTitle>
          <CardDescription>
            {user && <>Bonjour {user.name}. </>}
            {description}
          </CardDescription>
        </CardHeader>
      </Card>
    </div>
  )
}
