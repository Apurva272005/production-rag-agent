import Markdown from 'react-markdown'
import remarkGfm from 'remark-gfm'

export default function MarkdownAnswer({ content }: { content: string }) {
  return (
    <div className="answer-content">
      <Markdown
        remarkPlugins={[remarkGfm]}
        skipHtml
        components={{
          a: ({ node: _node, ...props }) => (
            <a {...props} target="_blank" rel="noopener noreferrer" />
          ),
          img: ({ alt }) => alt ? <span>[Image: {alt}]</span> : null,
          table: ({ node: _node, ...props }) => (
            <div className="answer-table-wrap"><table {...props} /></div>
          ),
        }}
      >
        {content}
      </Markdown>
    </div>
  )
}
