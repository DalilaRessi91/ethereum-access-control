// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

contract VoucherToken {
    mapping(address => bool) public issuers;
    mapping(bytes32 => bool) public used;
    mapping(address => uint256) public balanceOf;

    constructor() {
        issuers[msg.sender] = true;
    }

    function redeem(address to, uint256 amount, uint256 id, uint8 v, bytes32 r, bytes32 s) external {
        bytes32 digest = keccak256(abi.encodePacked(address(this), block.chainid, to, amount, id));
        require(!used[digest], "used");
        used[digest] = true;
        address signer = ecrecover(digest, v, r, s);
        require(signer != address(0) && issuers[signer], "bad signature");
        balanceOf[to] += amount;
    }
}
