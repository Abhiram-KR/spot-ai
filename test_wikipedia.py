from app.connectors.wikipedia_client import WikipediaClient

client = WikipediaClient()

wiki = client.get_summary("Mysore Palace")

print(wiki)