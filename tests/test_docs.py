"""Money documents are saved as files on the PC so the owner keeps a paper trail."""
from bravo import docs, pc
from tests.test_web import web, wait  # noqa: F401  (reuse the live-server fixture)


def test_save_and_list_documents(settings):
    assert docs.list_documents(settings) == []            # nothing yet, folder may not exist
    p = docs.save_document(settings, "invoice", "Amount due: $500", "Invoice for Dave")
    assert p.exists() and p.read_text().startswith("Amount due")
    assert p.parent == settings.documents
    listed = docs.list_documents(settings)
    assert len(listed) == 1 and listed[0]["name"] == p.name and listed[0]["size"] > 0


def test_slug_is_filesystem_safe():
    # _slug strips punctuation; a messy title becomes a clean filename
    assert docs._slug("Estimate: Dave's kitchen!! (200 sqft)") == "estimate-dave-s-kitchen-200-sqft"
    assert docs._slug("") == "document"


def test_open_folder_is_windows_only_here():
    assert pc.act("folder", "/tmp") == "That one works on Windows only."


def test_earn_saves_a_document_and_lists_it(web, settings):
    assert web("/api/documents")["documents"] == []
    job = wait(web, web("/api/earn", {"kind": "estimate", "details": "Fence, $300"})["job"])
    assert job["status"] == "done" and job.get("doc")      # a file was written
    docs_now = web("/api/documents")["documents"]
    assert len(docs_now) == 1 and docs_now[0]["name"] == job["doc"]
    assert (settings.documents / job["doc"]).exists()


def test_open_documents_route_answers_cleanly(web):
    assert "Windows only" in web("/api/documents/open", {"go": True})["message"]
