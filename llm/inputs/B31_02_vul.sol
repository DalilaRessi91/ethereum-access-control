// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

contract GiftCards {
    address public issuer;
    mapping(uint256 => bytes32) private codes;
    mapping(uint256 => uint256) public value;

    constructor() {
        issuer = msg.sender;
    }

    function issue(uint256 id, bytes32 code) external payable {
        require(msg.sender == issuer);
        codes[id] = code;
        value[id] = msg.value;
    }

    function redeem(uint256 id, bytes32 code) external {
        require(codes[id] != bytes32(0) && codes[id] == code);
        uint256 amount = value[id];
        value[id] = 0;
        codes[id] = bytes32(0);
        payable(msg.sender).transfer(amount);
    }
}
