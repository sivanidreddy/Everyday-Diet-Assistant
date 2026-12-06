import asyncio
import pytest
from app.research import extract, split_text, fetch_document

def test_abstract_extraction_preserves_scope_and_date():
    xml='<PubmedArticle><Journal><JournalIssue><PubDate><Year>2025</Year><Month>May</Month></PubDate></JournalIssue></Journal><Abstract><AbstractText Label="RESULTS">'+('An abstract sentence. '*30)+'</AbstractText></Abstract></PubmedArticle>'
    content,date=extract(xml,'https://pubmed.ncbi.nlm.nih.gov/40298934/')
    assert date=='2025 May'
    assert 'abstract sentence' in content

def test_missing_article_rejected_instead_of_indexing_navigation():
    with pytest.raises(ValueError):extract('<html><nav>Menu</nav></html>','https://www.niddk.nih.gov/example')

def test_chunks_fit_embedding_context_with_overlap():
    text='x'*5000;chunks=split_text(text)
    assert len(chunks)==4
    assert all(len(c)<=1600 for c in chunks)

def test_external_redirect_host_is_not_fetchable():
    with pytest.raises(ValueError,match='approved hosts'):
        asyncio.run(fetch_document(None,'https://example.com/private'))
