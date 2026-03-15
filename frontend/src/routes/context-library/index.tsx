import { createFileRoute } from "@tanstack/react-router";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { Plus, FileText, Trash2, X } from "lucide-react";
import {
  listContextDocuments,
  createContextDocument,
  deleteContextDocument,
} from "../../api/context-documents";
import type { ContextDocument } from "../../api/context-documents";
import { Card } from "../../components/ui/Card";
import { Button } from "../../components/ui/Button";

export const Route = createFileRoute("/context-library/")({
  component: ContextLibraryPage,
});

function ContextLibraryPage() {
  const queryClient = useQueryClient();
  const [activeTag, setActiveTag] = useState<string | undefined>(undefined);
  const [showForm, setShowForm] = useState(false);
  const [deleteConfirm, setDeleteConfirm] = useState<string | null>(null);

  const { data: documents = [], isLoading } = useQuery({
    queryKey: ["context-documents", activeTag],
    queryFn: () => listContextDocuments(activeTag),
  });

  const createMutation = useMutation({
    mutationFn: createContextDocument,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["context-documents"] });
      setShowForm(false);
    },
  });

  const deleteMutation = useMutation({
    mutationFn: deleteContextDocument,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["context-documents"] });
      setDeleteConfirm(null);
    },
  });

  const allTags = Array.from(
    new Set(documents.flatMap((d: ContextDocument) => d.tags))
  ).sort();

  return (
    <div className="flex flex-col gap-6 max-w-5xl">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-text">Context Library</h2>
          <p className="text-muted mt-1">
            {documents.length} document{documents.length !== 1 ? "s" : ""}
          </p>
        </div>
        <Button onClick={() => setShowForm(true)}>
          <Plus size={16} /> New Document
        </Button>
      </div>

      {allTags.length > 0 && (
        <div className="flex flex-wrap gap-2">
          <button
            onClick={() => setActiveTag(undefined)}
            className={`text-xs px-3 py-1 rounded-full transition-colors cursor-pointer ${
              activeTag === undefined
                ? "bg-primary text-white"
                : "bg-[#EEF2FF] text-primary hover:bg-primary/20"
            }`}
          >
            All
          </button>
          {allTags.map((tag) => (
            <button
              key={tag}
              onClick={() => setActiveTag(tag === activeTag ? undefined : tag)}
              className={`text-xs px-3 py-1 rounded-full transition-colors cursor-pointer ${
                tag === activeTag
                  ? "bg-primary text-white"
                  : "bg-[#EEF2FF] text-primary hover:bg-primary/20"
              }`}
            >
              {tag}
            </button>
          ))}
        </div>
      )}

      {showForm && (
        <CreateForm
          onSubmit={(data) => createMutation.mutate(data)}
          onCancel={() => setShowForm(false)}
          isSubmitting={createMutation.isPending}
        />
      )}

      {isLoading ? (
        <p className="text-muted text-sm">Loading...</p>
      ) : documents.length === 0 ? (
        <Card className="text-center py-12">
          <FileText size={40} className="mx-auto text-muted mb-3" />
          <p className="text-muted">No documents yet.</p>
        </Card>
      ) : (
        <div className="flex flex-col gap-3">
          {documents.map((doc: ContextDocument) => (
            <Card key={doc.id} className="flex flex-col gap-2">
              <div className="flex items-start justify-between">
                <div className="flex-1 min-w-0">
                  <h3 className="font-semibold text-text">{doc.name}</h3>
                  <p className="text-sm text-muted mt-1 line-clamp-2">
                    {doc.content}
                  </p>
                </div>
                {deleteConfirm === doc.id ? (
                  <div className="flex items-center gap-1 shrink-0 ml-3">
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => deleteMutation.mutate(doc.id)}
                    >
                      Confirm
                    </Button>
                    <button
                      onClick={() => setDeleteConfirm(null)}
                      className="text-muted hover:text-text cursor-pointer p-1"
                    >
                      <X size={14} />
                    </button>
                  </div>
                ) : (
                  <button
                    onClick={() => setDeleteConfirm(doc.id)}
                    className="text-muted hover:text-error cursor-pointer transition-colors p-1 shrink-0 ml-3"
                    title="Delete"
                  >
                    <Trash2 size={14} />
                  </button>
                )}
              </div>
              {doc.tags.length > 0 && (
                <div className="flex flex-wrap gap-1">
                  {doc.tags.map((tag) => (
                    <button
                      key={tag}
                      onClick={() =>
                        setActiveTag(tag === activeTag ? undefined : tag)
                      }
                      className="text-xs bg-[#EEF2FF] text-primary px-2 py-0.5 rounded-full cursor-pointer hover:bg-primary/20 transition-colors"
                    >
                      {tag}
                    </button>
                  ))}
                </div>
              )}
              <p className="text-xs text-muted">
                Updated {new Date(doc.updated_at).toLocaleDateString()}
              </p>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}

function CreateForm({
  onSubmit,
  onCancel,
  isSubmitting,
}: {
  onSubmit: (data: { name: string; content: string; tags: string[] }) => void;
  onCancel: () => void;
  isSubmitting: boolean;
}) {
  const [name, setName] = useState("");
  const [content, setContent] = useState("");
  const [tagsInput, setTagsInput] = useState("");

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const tags = tagsInput
      .split(",")
      .map((t) => t.trim())
      .filter(Boolean);
    onSubmit({ name, content, tags });
  };

  return (
    <Card>
      <form onSubmit={handleSubmit} className="flex flex-col gap-3">
        <h3 className="font-semibold text-text">New Document</h3>
        <input
          type="text"
          placeholder="Document name"
          value={name}
          onChange={(e) => setName(e.target.value)}
          required
          className="border border-border rounded-lg px-3 py-2 text-sm bg-background text-text focus:outline-none focus:ring-2 focus:ring-primary/30"
        />
        <textarea
          placeholder="Content..."
          value={content}
          onChange={(e) => setContent(e.target.value)}
          required
          rows={4}
          className="border border-border rounded-lg px-3 py-2 text-sm bg-background text-text focus:outline-none focus:ring-2 focus:ring-primary/30 resize-y"
        />
        <input
          type="text"
          placeholder="Tags (comma-separated)"
          value={tagsInput}
          onChange={(e) => setTagsInput(e.target.value)}
          className="border border-border rounded-lg px-3 py-2 text-sm bg-background text-text focus:outline-none focus:ring-2 focus:ring-primary/30"
        />
        <div className="flex gap-2 justify-end">
          <Button variant="ghost" size="sm" type="button" onClick={onCancel}>
            Cancel
          </Button>
          <Button size="sm" type="submit" disabled={isSubmitting}>
            {isSubmitting ? "Saving..." : "Save"}
          </Button>
        </div>
      </form>
    </Card>
  );
}
