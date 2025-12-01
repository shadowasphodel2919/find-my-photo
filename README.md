curl -F "file=@samples/me.jpg" http://localhost:8000/search

docker exec -it findmyphoto-api python drive_stream_indexer_service_account.py --folder-id <folder_id> --credentials ./client_desktop.json --save-every 50