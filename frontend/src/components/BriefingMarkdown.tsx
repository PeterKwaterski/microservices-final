import Markdown from "react-markdown";

type BriefingMarkdownProps = {
  markdown: string;
};

export function BriefingMarkdown({ markdown }: BriefingMarkdownProps) {
  return (
    <div className="briefing-markdown text-sm leading-relaxed text-white/90">
    <Markdown
      components={{
        h1: ({ children }) => <h1 className="text-lg font-semibold mt-4 mb-2">{children}</h1>,
        h2: ({ children }) => <h2 className="text-base font-semibold mt-4 mb-2">{children}</h2>,
        h3: ({ children }) => <h3 className="text-sm font-semibold mt-3 mb-1">{children}</h3>,
        p: ({ children }) => <p className="mb-3">{children}</p>,
        ul: ({ children }) => <ul className="list-disc pl-5 mb-3 space-y-1">{children}</ul>,
        ol: ({ children }) => <ol className="list-decimal pl-5 mb-3 space-y-1">{children}</ol>,
        li: ({ children }) => <li>{children}</li>,
        strong: ({ children }) => <strong className="font-semibold text-white">{children}</strong>,
        a: ({ href, children }) => (
          <a href={href} className="text-sky-300 underline hover:text-sky-200" target="_blank" rel="noreferrer">
            {children}
          </a>
        ),
      }}
    >
      {markdown}
    </Markdown>
    </div>
  );
}
