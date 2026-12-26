# Sơn Trà photo journal

The manifest contains ten editorial sample posts. Use the optimized WebP files in the owner's Son Tra Seed archive (the media/ folder). Photos are intentionally not committed to the public repository.

From backend/, after migrations, with an existing active author and the local database configured:

    python manage.py seed_son_tra_posts --author-email YOUR_EMAIL --media-dir PATH_TO_MEDIA

The command creates drafts by default. Add --publish only if the owner and recognizable people have consented to publication. It does not create fake comments, likes, or followers, and does not modify existing posts on reruns.

Use a local database for local testing. Do not put credentials into source control.
