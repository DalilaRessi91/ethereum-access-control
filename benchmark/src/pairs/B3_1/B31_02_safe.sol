// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

contract GiftCards {
    address public issuer;
    mapping(uint256 => bytes32) private codeHashes;
    mapping(uint256 => uint256) public value;

    constructor() {
        issuer = msg.sender;
    }

    function issue(uint256 id, bytes32 codeHash) external payable {
        require(msg.sender == issuer);
        codeHashes[id] = codeHash;
        value[id] = msg.value;
    }

    function redeem(uint256 id, bytes32 code) external {
        require(codeHashes[id] != bytes32(0) && codeHashes[id] == keccak256(abi.encodePacked(code)));
        uint256 amount = value[id];
        value[id] = 0;
        codeHashes[id] = bytes32(0);
        payable(msg.sender).transfer(amount);
    }
}
