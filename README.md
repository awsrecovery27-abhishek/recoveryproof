# RecoveryProof

AWS Backup Recovery Verification System

## Problem
Restoring a backup is not enough. We must prove the recovered file is not corrupted.

## AWS Services Used
- Amazon S3 - Store backup files
- AWS Lambda - Verify file hash
- Amazon DynamoDB - Store original SHA-256 hash

## How It Works
1. Register the original file
2. Store its SHA-256 hash in DynamoDB
3. Recover the file from backup
4. Lambda verifies the recovered file hash
5. Result: PASS or FAIL

## Live Website
https://awsrecovery27-abhishek.github.io/recoveryproof/

## Author
Garapati Abhishek
MIC College, Vijayawada
